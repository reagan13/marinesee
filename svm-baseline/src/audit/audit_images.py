import sys
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from audit_common import (AUDIT, DATA, ROOT, ensure_dirs, image_path, load_grid17,
                          load_hold, load_manifest, load_split, read_json,
                          write_csv, write_json)
from image_quality import box_iou, crop_metrics, flag_crop, flag_original, image_metrics, thresholds
from near_duplicates import add_phashes, find_pairs

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from opencv_crop_proposals import propose_boxes

VALIDATION_FLAGS = ("likely_blur", "small_foreground", "background_heavy",
                    "low_plant_density", "whole_frame_proposal_fallback")


def scan_originals(records):
    rows = []
    for number, record in enumerate(records, 1):
        image = cv2.imread(str(image_path(record["path"])), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"Could not decode {record['path']}")
        metrics = image_metrics(image, with_boxes=True)
        boxes = metrics.pop("proposal_boxes")
        rows.append({**record, **metrics, "proposal_boxes": boxes})
        if number % 400 == 0:
            print(f"scanned {number}/{len(records)} originals", flush=True)
    return rows


def crop_manifests():
    manifests = sorted((DATA / "processed" / "phase-3" / "full-review").rglob("crops.json"))
    for manifest in manifests:
        for crop in read_json(manifest):
            if crop["decision"] == "approved":
                yield manifest.parent, crop


def scan_crops(original_rows):
    sources = {row["path"]: row for row in original_rows}
    rows = []
    for number, (directory, crop) in enumerate(crop_manifests(), 1):
        source = sources[crop["source"]]
        crop_file = directory / crop["file"]
        with Image.open(crop_file) as handle:
            actual_width, actual_height = handle.size
            preview = handle.convert("RGB")
            preview.thumbnail((450, 450))
            image = cv2.cvtColor(np.asarray(preview), cv2.COLOR_RGB2BGR)
        metrics = crop_metrics(image, source, actual_width, actual_height)
        x, y, width, height = crop["bounds"]
        proposals = source.get("proposal_boxes") or [
            (item["x"], item["y"], item["width"], item["height"])
            for item in propose_boxes(cv2.imread(str(image_path(source["path"])), cv2.IMREAD_COLOR))]
        bounds_ok = (x >= 0 and y >= 0 and x + width <= source["decoded_width"]
                     and y + height <= source["decoded_height"])
        rows.append({
            "file": crop["file"], "manifest": str(directory.relative_to(DATA)),
            "source": crop["source"], "species": crop["species"], "group": crop["group"],
            "bounds": ";".join(str(value) for value in crop["bounds"]),
            "bounds_in_source": bounds_ok,
            "file_matches_bounds": actual_width == width and actual_height == height,
            "proposal_iou": max((box_iou((x, y, width, height), box) for box in proposals), default=0.0),
            **metrics,
        })
        if number % 2000 == 0:
            print(f"scanned {number} crops", flush=True)
    if len(rows) != 9805:
        raise ValueError(f"Expected 9805 approved crops, found {len(rows)}")
    return rows


def flag_rows(originals, crops):
    train = [row for row in originals if row["split"] == "train" and row["eligible"]]
    limits = thresholds(train, crops)
    for row in originals:
        row["flags"] = ";".join(flag_original(row, limits))
    for row in crops:
        row["flags"] = ";".join(flag_crop(row, limits))
        if not row["bounds_in_source"]:
            row["flags"] += ";bounds_outside_source"
        if not row["file_matches_bounds"]:
            row["flags"] += ";crop_file_bounds_mismatch"
    return limits


def validation_comparison(originals, predictions):
    by_path = {}
    for row in originals:
        row_copy = dict(row)
        row_copy["model_prediction"] = predictions.get(row["path"], "")
        row_copy["correct"] = row["species"] == row_copy["model_prediction"]
        row_copy["flags"] = row["flags"].split(";") if row["flags"] else []
        by_path[row["path"]] = row_copy
    validation = [row for row in by_path.values() if row["split"] == "validation"]
    if len(validation) != 382 or any(not row["model_prediction"] for row in validation):
        raise ValueError("Grid 17 predictions do not cover all validation photos")
    correct = [row for row in validation if row["correct"]]
    incorrect = [row for row in validation if not row["correct"]]
    comparison = {
        "validation_photos": len(validation),
        "correct": len(correct),
        "incorrect": len(incorrect),
        "flags": {
            flag: {
                "correct_photos": sum(flag in row["flags"] for row in correct),
                "incorrect_photos": sum(flag in row["flags"] for row in incorrect),
                "correct_rate": sum(flag in row["flags"] for row in correct) / len(correct),
                "incorrect_rate": sum(flag in row["flags"] for row in incorrect) / len(incorrect),
            }
            for flag in VALIDATION_FLAGS
        },
        "mean_metrics": {
            key: {
                "correct": float(np.mean([row[key] for row in correct])),
                "incorrect": float(np.mean([row[key] for row in incorrect])),
            }
            for key in ("blur_variance", "plant_fraction", "largest_plant_fraction", "frame_density_score")
        },
        "photos": [{key: row[key] for key in ("path", "species", "model_prediction", "correct",
                                              "group", "flags", "blur_variance", "plant_fraction",
                                              "largest_plant_fraction", "frame_density_score")}
                   for row in validation],
    }
    groups = defaultdict(list)
    for row in validation:
        groups[row["group"]].append(row)
    paired = []
    for group, rows in groups.items():
        if len(rows) < 2:
            continue
        outcomes = {row["correct"] for row in rows}
        predicted = {row["model_prediction"] for row in rows}
        if len(outcomes) == 1 and len(predicted) == 1:
            continue
        paired.append({
            "group": group,
            "species": rows[0]["species"],
            "observation_ids": sorted({row["observation_id"] for row in rows}),
            "outcome_changed": len(outcomes) == 2,
            "prediction_changed": len(predicted) > 1,
            "photos": [{key: row[key] for key in ("path", "model_prediction", "correct", "flags",
                                                  "plant_fraction", "largest_plant_fraction",
                                                  "blur_variance", "frame_density_score")}
                       for row in rows],
        })
    paired.sort(key=lambda group: (not group["outcome_changed"], group["group"]))
    return comparison, paired


def main():
    ensure_dirs()
    split = load_split()
    held = load_hold()
    manifest = {row["path"]: row for row in load_manifest()}
    records = []
    for row in split["photos"]:
        if row["split"] == "test":
            continue
        source = manifest[row["path"]]
        records.append({
            "path": row["path"], "species": row["species"], "group": row["group"],
            "split": row["split"], "eligible": row["path"] not in held,
            "observation_id": source["observation_id"], "photo_id": source["photo_id"],
            "sha256": source["sha256"], "dhash": source["dhash"],
        })
    raw_originals = AUDIT / "images" / "original-metrics-raw.json"
    if raw_originals.exists():
        originals = read_json(raw_originals)
        if len(originals) != len(records):
            raise ValueError("Cached original metrics do not match the split")
    else:
        originals = scan_originals(records)
        write_json(raw_originals, originals)
    raw_crops = AUDIT / "images" / "crop-metrics-raw.json"
    if raw_crops.exists():
        crops = read_json(raw_crops)
        if len(crops) != 9805:
            raise ValueError("Cached crop metrics do not match the approved crop count")
    else:
        crops = scan_crops(originals)
        write_json(raw_crops, crops)
    limits = flag_rows(originals, crops)
    prediction_list, _ = load_grid17()
    validation_paths = sorted(row["path"] for row in originals if row["split"] == "validation")
    predictions = dict(zip(validation_paths, prediction_list))
    comparison, paired = validation_comparison(originals, predictions)
    hash_cache = AUDIT / "images" / "original-hashes.json"
    if hash_cache.exists():
        duplicate_rows = read_json(hash_cache)
        if len(duplicate_rows) != len(records):
            raise ValueError("Cached hashes do not match the original count")
    else:
        duplicate_rows = [{**row, "absolute_path": str(image_path(row["path"]))} for row in records]
        duplicate_rows = add_phashes(duplicate_rows)
        write_json(hash_cache, duplicate_rows)
    pairs = find_pairs(duplicate_rows)
    original_columns = [key for key in originals[0] if key != "proposal_boxes"] + ["flags"]
    crop_columns = list(crops[0].keys())
    write_csv(AUDIT / "images" / "original-metrics.csv", originals, original_columns)
    write_csv(AUDIT / "images" / "crop-metrics.csv", crops, crop_columns)
    write_json(AUDIT / "images" / "thresholds.json", limits)
    write_json(AUDIT / "images" / "validation-flag-comparison.json", comparison)
    write_json(AUDIT / "images" / "paired-views.json", paired)
    write_json(AUDIT / "images" / "near-duplicates.json", pairs)
    write_csv(AUDIT / "images" / "near-duplicates.csv", pairs, list(pairs[0].keys()) if pairs else ["first_path"])
    summary = {
        "originals_scanned": len(originals),
        "eligible_training_originals": sum(row["eligible"] and row["split"] == "train" for row in originals),
        "training_hold_scanned": sum(not row["eligible"] for row in originals),
        "validation_originals": sum(row["split"] == "validation" for row in originals),
        "approved_crops_scanned": len(crops),
        "crop_source_photos": len({row["source"] for row in crops}),
        "crops_by_species": dict(Counter(row["species"] for row in crops)),
        "crops_by_group": dict(Counter(row["group"] for row in crops)),
        "original_flag_counts": dict(Counter(flag for row in originals for flag in row["flags"].split(";") if flag)),
        "crop_flag_counts": dict(Counter(flag for row in crops for flag in row["flags"].split(";") if flag)),
        "near_duplicate_pairs": len(pairs),
        "near_duplicate_cross_label_pairs": sum("cross_label" in row["reasons"] for row in pairs),
        "near_duplicate_train_validation_pairs": sum("train_validation" in row["reasons"] for row in pairs),
        "paired_validation_groups": len(paired),
        "paired_validation_groups_with_changed_outcome": sum(row["outcome_changed"] for row in paired),
        "validation_correct": comparison["correct"],
        "validation_incorrect": comparison["incorrect"],
    }
    write_json(AUDIT / "images" / "image-audit-summary.json", summary)
    print(summary)


if __name__ == "__main__":
    main()

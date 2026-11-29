"""Audit Phase 4 preprocessing without changing the frozen training inputs."""

import argparse
import json
from collections import Counter, defaultdict
from itertools import combinations
from statistics import median

import numpy as np
from PIL import Image

from phase4_artifacts import read_json, write_json
from phase4_inputs import Samples, load_features, sha256
from phase4_runner import _evaluate
from run_phase4 import DEFAULT_FEATURE_FILE, DEFAULT_OUTPUT_DIR, WORKSPACE


SPLIT_FILE = WORKSPACE / "data/phase-2/split.json"
HOLD_FILE = WORKSPACE / "data/phase-3/training-holds.json"
REVIEW_DIR = WORKSPACE / "data/processed/phase-3/full-review"
AUDIT_DIR = DEFAULT_OUTPUT_DIR / "preprocessing-audit"
BASELINE = {"kernel": "rbf", "C": 1, "gamma": 0.001, "class_weight": "balanced"}
COLOR = np.arange(48)
TEXTURE = np.arange(48, 304)
EDGES = np.arange(304, 448)


def feature_blocks(train, validation, expected):
    subsets = {
        "all": np.arange(448),
        "color_only": COLOR,
        "texture_only": TEXTURE,
        "edge_direction_only": EDGES,
        "without_color": np.concatenate((TEXTURE, EDGES)),
        "without_texture": np.concatenate((COLOR, EDGES)),
        "without_edge_direction": np.concatenate((COLOR, TEXTURE)),
    }
    results = {}
    for name, columns in subsets.items():
        settings = {**BASELINE, "gamma": BASELINE["gamma"] * 448 / len(columns)}
        samples = [Samples(s.keys, s.features[:, columns], s.labels) for s in (train, validation)]
        _, scores = _evaluate(settings, *samples)
        if name == "all" and scores["validation_predictions"] != expected:
            raise ValueError("The full feature control did not reproduce the saved predictions")
        results[name] = {"features": len(columns), "settings": settings,
                         "training": scores["training"], "validation": scores["validation"]}
        print(name, scores["validation"], flush=True)
    return results


def crop_distribution(photos):
    sources = defaultdict(list)
    crops_by_species = Counter()
    crops_by_group = Counter()
    cropped_area = []
    overlap_pairs = 0
    overlap_sources = 0
    identical_pairs = 0
    for manifest in REVIEW_DIR.rglob("crops.json"):
        for crop in read_json(manifest):
            if crop["decision"] == "approved":
                sources[crop["source"]].append(tuple(crop["bounds"]))
                crops_by_species[crop["species"]] += 1
                crops_by_group[crop["group"]] += 1
    for source, boxes in sources.items():
        with Image.open(WORKSPACE.parent / source) as image:
            area = image.width * image.height
        cropped_area.extend(w * h / area for _, _, w, h in boxes)
        source_overlap = sum(_overlap(a, b) >= 0.8 for a, b in combinations(boxes, 2))
        overlap_pairs += source_overlap
        overlap_sources += bool(source_overlap)
        identical_pairs += sum(a == b for a, b in combinations(boxes, 2))
    if len(cropped_area) != 9805:
        raise ValueError("Approved crop manifests did not match the frozen crop count")
    training = [photo for photo in photos.values() if photo["split"] == "train"]
    return {
        "crop_count": len(cropped_area),
        "training_original_count": len(training),
        "crop_source_photos": len(sources),
        "crop_source_groups": len(crops_by_group),
        "crops_by_species": dict(crops_by_species),
        "originals_by_species": dict(Counter(p["species"] for p in training)),
        "largest_crop_groups": crops_by_group.most_common(3),
        "median_crop_area_fraction": median(cropped_area),
        "crops_at_most_quarter_area": sum(a <= 0.25 for a in cropped_area),
        "same_source_pairs_at_least_80_percent_iou": overlap_pairs,
        "sources_with_overlapping_pairs": overlap_sources,
        "identical_same_source_pairs": identical_pairs,
    }


def _overlap(first, second):
    x, y, w, h = first
    a, b, c, d = second
    intersection = max(0, min(x + w, a + c) - max(x, a)) * max(0, min(y + h, b + d) - max(y, b))
    return intersection / (w * h + c * d - intersection)


def photo_audit(photos, validation, predictions):
    orientation = Counter()
    outcomes = defaultdict(set)
    review = []
    for path, photo in photos.items():
        with Image.open(WORKSPACE.parent / path) as image:
            orientation[photo["split"]] += image.getexif().get(274, 1) in range(2, 9)
    for path, label, prediction in zip(validation.keys, validation.labels, predictions, strict=True):
        group = photos[path]["group"]
        outcomes[label, group].add(label == prediction)
        if label in ("Cymodocea serrulata", "Halophila minor") and label != prediction:
            review.append({"path": path, "label": str(label), "prediction": prediction, "group": group})
    return {
        "validation_photos": len(validation.keys),
        "correct": int(np.count_nonzero(validation.labels == predictions)),
        "mixed_outcome_species_observation_groups": sum(len(values) == 2 for values in outcomes.values()),
        "nonstandard_exif_orientation_counts": dict(orientation),
        "priority_label_and_visibility_review": review,
    }


def resolution_probe(size, photos, train, validation, expected):
    path = AUDIT_DIR / f"features-{size}.jsonl"
    vectors = {}
    with path.open("rb") as stream:
        for line in stream:
            row = json.loads(line)
            image_path = row["path"]
            photo = photos[image_path]
            if image_path in vectors or any(row[k] != photo[k] for k in ("species", "group", "split")):
                raise ValueError(f"Invalid resolution probe row: {image_path}")
            vector = np.asarray(row["features"], dtype=np.float64)
            if vector.shape != (448,) or not np.isfinite(vector).all():
                raise ValueError(f"Invalid feature vector for {image_path}")
            vectors[image_path] = vector
    if vectors.keys() != photos.keys():
        raise ValueError("Resolution probe image keys differ from the frozen split and hold")
    samples = [Samples(s.keys, np.stack([vectors[k] for k in s.keys]), s.labels)
               for s in (train, validation)]
    if size == 128 and not all(np.allclose(a.features, b.features, atol=1e-12, rtol=1e-12)
                               for a, b in zip(samples, (train, validation))):
        raise ValueError("The 128-pixel extraction control differs from the frozen features")
    _, scores = _evaluate(BASELINE, *samples)
    if size == 128 and scores["validation_predictions"] != expected:
        raise ValueError("The 128-pixel control predictions differ from saved predictions")
    return {"max_side_pixels": size, "input_sha256": sha256(path),
            "training": scores["training"], "validation": scores["validation"],
            "per_species": scores["per_species"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-resolution", action="store_true",
                        help="Score the separately extracted 128- and 256-pixel probe vectors.")
    args = parser.parse_args()
    features = load_features(DEFAULT_FEATURE_FILE, SPLIT_FILE, HOLD_FILE)
    train, validation = features.training["originals"], features.validation
    held_paths = {row["path"] for row in read_json(HOLD_FILE)}
    photos = {p["path"]: p for p in read_json(SPLIT_FILE)["photos"]
              if p["split"] in ("train", "validation") and p["path"] not in held_paths}
    leader = read_json(DEFAULT_OUTPUT_DIR / "candidates/originals/17/result.json")
    expected = leader["validation_predictions"]
    report = {
        "input_hashes": features.input_hashes,
        "baseline": {"training_set": "originals", "grid_index": 17, "settings": BASELINE},
        "photo_audit": photo_audit(photos, validation, expected),
        "crop_distribution": crop_distribution(photos),
        "feature_block_ablation": feature_blocks(train, validation, expected),
    }
    if args.compare_resolution:
        report["resolution_probe"] = [resolution_probe(size, photos, train, validation, expected)
                                      for size in (128, 256)]
        for probe in report["resolution_probe"]:
            print(f"{probe['max_side_pixels']} px", probe["validation"], flush=True)
    output = AUDIT_DIR / "audit-results.json"
    write_json(output, report)
    print(f"Wrote the preprocessing audit to {output}")


if __name__ == "__main__":
    main()

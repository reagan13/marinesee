import sys
from pathlib import Path

import cv2
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

from audit_common import AUDIT, LABELS, ensure_dirs, image_path, load_hold, load_split, read_json, write_csv, write_json
from audit_features import extract_features
from region_rules import RULES, crop_region, region_box

BASELINE = {"kernel": "rbf", "C": 1, "gamma": 0.001, "class_weight": "balanced"}


def records():
    split = load_split()
    held = load_hold()
    rows = [row for row in split["photos"] if row["split"] in ("train", "validation")
            and (row["split"] == "validation" or row["path"] not in held)]
    rows.sort(key=lambda row: row["path"])
    return rows


def build_features(rows):
    cache = AUDIT / "pilots" / "plant-region-features.npz"
    box_cache = AUDIT / "pilots" / "plant-region-boxes.json"
    keys = np.array([row["path"] for row in rows])
    if cache.exists() and box_cache.exists():
        loaded = np.load(cache, allow_pickle=False)
        if np.array_equal(loaded["keys"], keys):
            return ({name: loaded[name] for name in ("full_frame", *RULES)},
                    {name: loaded[f"{name}_fallback"].astype(bool) for name in RULES},
                    read_json(box_cache))
    arrays = {name: [] for name in ("full_frame", *RULES)}
    fallbacks = {name: [] for name in RULES}
    boxes = []
    for number, row in enumerate(rows, 1):
        image = cv2.imread(str(image_path(row["path"])), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"Could not decode {row['path']}")
        arrays["full_frame"].append(extract_features(image))
        row_boxes = {}
        for rule in RULES:
            box, fallback = region_box(image, rule)
            pixels = crop_region(image, box)
            if pixels.size == 0:
                raise ValueError(f"Empty region for {row['path']} rule {rule}")
            arrays[rule].append(extract_features(pixels))
            fallbacks[rule].append(fallback)
            row_boxes[rule] = list(box) + [fallback]
        boxes.append(row_boxes)
        if number % 300 == 0:
            print(f"extracted {number}/{len(rows)} plant-region candidates", flush=True)
    result = {name: np.stack(values) for name, values in arrays.items()}
    np.savez_compressed(
        cache, keys=keys, **result,
        **{f"{name}_fallback": np.array(values, dtype=np.uint8) for name, values in fallbacks.items()},
    )
    write_json(box_cache, boxes)
    return result, {name: np.array(values, dtype=bool) for name, values in fallbacks.items()}, boxes


def grouped_cv(features, labels, groups):
    scores = {}
    splitter = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=42)
    with threadpool_limits(limits=1):
        for name, values in features.items():
            if name == "full_frame":
                continue
            oof = np.empty(len(labels), dtype=int)
            for train_index, hold_index in splitter.split(values, labels, groups):
                model = make_pipeline(StandardScaler(), SVC(**BASELINE))
                model.fit(values[train_index], labels[train_index])
                oof[hold_index] = model.predict(values[hold_index])
            scores[name] = {
                "training_group_cv_accuracy": float(accuracy_score(labels, oof)),
                "training_group_cv_macro_f1": float(f1_score(
                    labels, oof, labels=np.arange(len(LABELS)), average="macro", zero_division=0)),
            }
            print(name, scores[name], flush=True)
    return scores


def score(labels, predictions):
    report = classification_report(labels, predictions, labels=np.arange(len(LABELS)),
                                   output_dict=True, zero_division=0)
    return {
        "accuracy": float(accuracy_score(labels, predictions)),
        "macro_f1": float(f1_score(labels, predictions, labels=np.arange(len(LABELS)),
                                   average="macro", zero_division=0)),
        "per_species_recall": {LABELS[index]: report[str(index)]["recall"]
                               for index in range(len(LABELS))},
        "per_species_support": {LABELS[index]: int(report[str(index)]["support"])
                                for index in range(len(LABELS))},
    }


def run():
    ensure_dirs()
    rows = records()
    features, fallbacks, boxes = build_features(rows)
    labels = np.array([LABELS.index(row["species"]) for row in rows], dtype=int)
    groups = np.array([row["group"] for row in rows])
    train = np.array([row["split"] == "train" for row in rows])
    validation = ~train
    cv_scores = grouped_cv({key: values[train] for key, values in features.items()},
                           labels[train], groups[train])
    selected = max(RULES, key=lambda rule: (cv_scores[rule]["training_group_cv_macro_f1"],
                                            cv_scores[rule]["training_group_cv_accuracy"]))
    results = {}
    with threadpool_limits(limits=1):
        for name in ("full_frame", selected):
            model = make_pipeline(StandardScaler(), SVC(**BASELINE))
            model.fit(features[name][train], labels[train])
            results[name] = {
                "preprocessing": name,
                "validation": score(labels[validation], model.predict(features[name][validation])),
                "training_accuracy": float(accuracy_score(labels[train], model.predict(features[name][train]))),
                "fallback_rate_training": 0.0 if name == "full_frame" else float(fallbacks[name][train].mean()),
                "fallback_rate_validation": 0.0 if name == "full_frame" else float(fallbacks[name][validation].mean()),
            }
    report = {
        "baseline_svm_settings": BASELINE,
        "training_originals": int(train.sum()),
        "validation_photos": int(validation.sum()),
        "feature_extractor_note": "Python re-extraction with identical 448-feature layout; full-frame control measured with the same code as the region rule",
        "candidate_rules": cv_scores,
        "selected_rule": selected,
        "results": results,
    }
    write_json(AUDIT / "pilots" / "plant-region-pilot.json", report)
    decision_rows = []
    for row, row_boxes in zip(rows, boxes):
        for rule in RULES:
            x, y, width, height, fallback = row_boxes[rule]
            decision_rows.append({"path": row["path"], "split": row["split"], "rule": rule,
                                  "x": x, "y": y, "width": width, "height": height,
                                  "fallback": bool(fallback)})
    write_csv(AUDIT / "pilots" / "plant-region-decisions.csv", decision_rows,
              ["path", "split", "rule", "x", "y", "width", "height", "fallback"])
    print(report)
    return report


if __name__ == "__main__":
    run()

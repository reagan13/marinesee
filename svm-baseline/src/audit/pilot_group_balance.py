from collections import Counter

import numpy as np
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

from audit_common import AUDIT, DATA, LABELS, ensure_dirs, feature_rows, read_json, write_json

BASELINE = {"kernel": "rbf", "C": 1, "gamma": 0.001, "class_weight": "balanced"}


def load_buckets():
    buckets = {"train_original": {}, "train_crop": {}, "validation": {}}
    for row in feature_rows():
        if row["split"] == "test":
            raise ValueError("Test rows must not enter an audit pilot")
        key = (row["split"], row["kind"])
        bucket = {"train": {"original": "train_original", "crop": "train_crop"},
                  "validation": {"original": "validation"}}[key[0]][key[1]]
        if row["path"] in buckets[bucket]:
            raise ValueError(f"Duplicate feature row: {row['path']}")
        buckets[bucket][row["path"]] = row
    expected = {"train_original": 2035, "train_crop": 9805, "validation": 382}
    if {name: len(rows) for name, rows in buckets.items()} != expected:
        raise ValueError("Frozen feature counts do not match the audit pilot contract")
    return buckets


def arrays(rows):
    keys = sorted(rows)
    features = np.stack([np.asarray(rows[key]["features"], dtype=np.float64) for key in keys])
    labels = np.array([rows[key]["species"] for key in keys])
    groups = np.array([rows[key]["group"] for key in keys])
    return keys, features, labels, groups


def group_weights(groups, strength):
    counts = Counter(groups)
    values = np.array([len(groups) / (len(counts) * counts[group]) for group in groups], dtype=float)
    values = values ** strength
    return values / values.mean()


def metrics(labels, predictions):
    report = classification_report(labels, predictions, labels=LABELS, output_dict=True, zero_division=0)
    return {
        "accuracy": float(accuracy_score(labels, predictions)),
        "macro_f1": float(f1_score(labels, predictions, labels=LABELS, average="macro", zero_division=0)),
        "per_species_recall": {label: report[label]["recall"] for label in LABELS},
        "per_species_support": {label: int(report[label]["support"]) for label in LABELS},
    }


def saved_result(name):
    path = DATA / "processed" / "phase-4" / "candidates" / name / "17" / "result.json"
    record = read_json(path)
    return {
        "accuracy": record["validation"]["accuracy"],
        "macro_f1": record["validation"]["macro_f1"],
        "per_species_recall": {label: record["per_species"][label]["recall"] for label in LABELS},
        "per_species_support": {label: int(record["per_species"][label]["support"]) for label in LABELS},
    }


def run():
    ensure_dirs()
    buckets = load_buckets()
    train_rows = {**buckets["train_original"], **buckets["train_crop"]}
    _, train_features, train_labels, train_groups = arrays(train_rows)
    validation_keys, validation_features, validation_labels, _ = arrays(buckets["validation"])
    results = {
        "originals_only_saved_grid17": saved_result("originals"),
        "originals_plus_crops_saved_grid17": saved_result("originals_plus_crops"),
    }
    for name, strength in (("group_balanced_full", 1.0), ("group_balanced_half", 0.5)):
        weights = group_weights(train_groups, strength)
        model = make_pipeline(StandardScaler(), SVC(**BASELINE))
        with threadpool_limits(limits=1):
            model.fit(train_features, train_labels, svc__sample_weight=weights)
            predictions = model.predict(validation_features)
        results[name] = {
            **metrics(validation_labels, predictions),
            "sample_weight_strength": strength,
            "sample_weight_min": float(weights.min()),
            "sample_weight_max": float(weights.max()),
            "distinct_training_groups": len(set(train_groups)),
            "training_rows": len(train_labels),
            "validation_keys_sha256": __import__("hashlib").sha256(
                "\n".join(validation_keys).encode("utf-8")).hexdigest(),
        }
        print(name, results[name]["accuracy"], results[name]["macro_f1"], flush=True)
    report = {
        "baseline_svm_settings": BASELINE,
        "training_set": "2035 originals plus 9805 approved crops",
        "validation_photos": len(validation_labels),
        "weighting": "inverse frequency of observation group across all training rows; class_weight=balanced retained",
        "results": results,
    }
    write_json(AUDIT / "pilots" / "group-balance-pilot.json", report)
    print(report)
    return report


if __name__ == "__main__":
    run()

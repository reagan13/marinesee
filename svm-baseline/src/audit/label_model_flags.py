import numpy as np
from scipy.special import softmax
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

from audit_common import AUDIT, LABELS, feature_rows, load_hold, write_json, write_csv

BASELINE = {"kernel": "rbf", "C": 1, "gamma": 0.001, "class_weight": "balanced"}


def training_originals():
    held = load_hold()
    rows = [row for row in feature_rows()
            if row["split"] == "train" and row["kind"] == "original" and row["path"] not in held]
    rows.sort(key=lambda row: row["path"])
    paths = tuple(row["path"] for row in rows)
    labels = np.array([LABELS.index(row["species"]) for row in rows], dtype=int)
    groups = np.array([row["group"] for row in rows])
    features = np.stack([np.asarray(row["features"], dtype=np.float64) for row in rows])
    return paths, labels, groups, features


def out_of_fold(paths, labels, groups, features, folds=5):
    predictions = np.zeros((len(labels), len(LABELS)), dtype=np.float64)
    splitter = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=42)
    with threadpool_limits(limits=1):
        for train_index, hold_index in splitter.split(features, labels, groups):
            model = make_pipeline(StandardScaler(), SVC(**BASELINE))
            model.fit(features[train_index], labels[train_index])
            predictions[hold_index] = softmax(model.decision_function(features[hold_index]), axis=1)
    return predictions


def issue_mask(labels, predictions):
    try:
        from cleanlab.filter import find_label_issues
        return find_label_issues(labels, predictions, filter_by="prune_by_noise_rate", n_jobs=1), "cleanlab"
    except Exception:
        top = np.argmax(predictions, axis=1)
        confidence = predictions[np.arange(len(labels)), labels]
        return top != labels, "argmax_fallback"


def margin(labels, predictions):
    correct = predictions[np.arange(len(labels)), labels]
    others = np.array([np.max(np.delete(row, label)) for row, label in zip(predictions, labels)])
    return correct - others


def run():
    paths, labels, groups, features = training_originals()
    predictions = out_of_fold(paths, labels, groups, features)
    flags, method = issue_mask(labels, predictions)
    margins = margin(labels, predictions)
    rows = []
    for index, path in enumerate(paths):
        if not flags[index]:
            continue
        rows.append({
            "path": path,
            "group": groups[index],
            "working_label": LABELS[labels[index]],
            "oof_prediction": LABELS[int(np.argmax(predictions[index]))],
            "oof_confidence": round(float(predictions[index, labels[index]]), 6),
            "oof_margin": round(float(margins[index]), 6),
            "flag_method": method,
        })
    rows.sort(key=lambda row: row["oof_margin"])
    all_rows = list(rows)
    rows = rows[:100]
    summary = {
        "method": f"{method}_top_margin_100",
        "training_photos": len(paths),
        "folds": 5,
        "group_column": "observation group",
        "svm_settings": BASELINE,
        "oof_accuracy": float(accuracy_score(labels, predictions.argmax(axis=1))),
        "oof_macro_f1": float(f1_score(labels, predictions.argmax(axis=1),
                                       labels=np.arange(len(LABELS)), average="macro", zero_division=0)),
        "flagged_photos": len(rows),
        "flagged_photos_before_ranking": len(all_rows),
    }
    write_json(AUDIT / "labels" / "model-label-flags-all.json", {"summary": summary, "flags": all_rows})
    write_json(AUDIT / "labels" / "model-label-flags.json", {"summary": summary, "flags": rows})
    write_csv(AUDIT / "labels" / "model-label-flags.csv", rows,
              ["path", "group", "working_label", "oof_prediction", "oof_confidence",
               "oof_margin", "flag_method"])
    print(summary)
    return summary, rows


if __name__ == "__main__":
    run()

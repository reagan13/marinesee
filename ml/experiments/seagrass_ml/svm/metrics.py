"""Validation-only metrics and the shared retake-threshold rule."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import accuracy_score, f1_score, precision_recall_fscore_support

from ml.src.identify import acceptance, choose_retake_threshold


def metric_document(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, Any]:
    labels = sorted({str(value) for value in y_true})
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=0
    )
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "per_class": {
            label: {
                "precision": float(precision[index]),
                "recall": float(recall[index]),
                "f1": float(f1[index]),
                "support": int(support[index]),
            }
            for index, label in enumerate(labels)
        },
        "labels": labels,
    }


def threshold_document(confidence: np.ndarray, correct: np.ndarray) -> dict[str, Any]:
    chosen = choose_retake_threshold(confidence, correct)
    stats = acceptance(confidence, correct, float(chosen["threshold"]))
    return {
        "retake_threshold": float(chosen["threshold"]),
        "retake_rule": str(chosen["rule"]),
        "study_line_met": bool(chosen["study_line_met"]),
        "val_accepted_accuracy": stats["accuracy"],
        "val_accepted_coverage": stats["coverage"],
        "val_accepted": stats["accepted"],
        "fit_scope": "validation only",
    }

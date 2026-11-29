"""Fit the fixed SVM and compute train/validation metrics (validation only)."""

from __future__ import annotations

import time

import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from ml.src.dataset_contract import TRAINABLE_SPECIES

from . import config


def _report(y_true: list[str], y_pred: np.ndarray) -> dict:
    raw = classification_report(
        y_true, y_pred, labels=list(TRAINABLE_SPECIES), output_dict=True, zero_division=0
    )
    per_class = {
        slug: {
            "precision": float(raw[slug]["precision"]),
            "recall": float(raw[slug]["recall"]),
            "f1": float(raw[slug]["f1-score"]),
            "support": int(raw[slug]["support"]),
        }
        for slug in TRAINABLE_SPECIES
    }
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "per_class": per_class,
        "labels": list(TRAINABLE_SPECIES),
    }


def evaluate(model, x: np.ndarray, y: list[str]) -> dict:
    pred = model.predict(x)
    return {
        "metrics": _report(y, pred),
        "confusion_matrix": confusion_matrix(y, pred, labels=list(TRAINABLE_SPECIES)).tolist(),
        "predictions": pred.tolist(),
    }


def fit_and_evaluate(
    x_train: np.ndarray,
    y_train: list[str],
    x_val: np.ndarray,
    y_val: list[str],
    class_weight,
) -> dict:
    from ml.src.train_svm import make_pipeline

    model = make_pipeline(
        config.RANDOM_STATE,
        kernel=config.BEST_PARAMS["kernel"],
        C=config.BEST_PARAMS["C"],
        gamma=config.BEST_PARAMS["gamma"],
        class_weight=class_weight,
        probability=config.PROBABILITY,
    )
    start = time.perf_counter()
    model.fit(x_train, y_train)
    fit_seconds = time.perf_counter() - start
    train = evaluate(model, x_train, y_train)
    val = evaluate(model, x_val, y_val)
    return {
        "model": model,
        "params": dict(config.BEST_PARAMS),
        "class_weight": class_weight,
        "fit_seconds": round(fit_seconds, 4),
        "train": train,
        "val": val,
        "train_val_gap_macro_f1": round(
            train["metrics"]["macro_f1"] - val["metrics"]["macro_f1"], 10
        ),
    }

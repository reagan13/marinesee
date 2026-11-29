"""Fit and select SVM configurations on the fixed validation split."""

from __future__ import annotations

import time
from typing import Any

import numpy as np
from ml.src.train_svm import make_pipeline

from . import config, metrics
from .data import digest


def fit_candidate(
    item: config.Candidate,
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    *,
    probability: bool = False,
) -> dict[str, Any]:
    model = make_pipeline(
        config.SEED,
        kernel=item.kernel,
        C=item.C,
        gamma=item.gamma,
        class_weight=item.class_weight,
        probability=probability,
    )
    started = time.perf_counter()
    model.fit(x_train, y_train)
    fit_seconds = time.perf_counter() - started
    train_pred = model.predict(x_train)
    val_pred = model.predict(x_val)
    train_metrics = metrics.metric_document(y_train, train_pred)
    validation_metrics = metrics.metric_document(y_val, val_pred)
    return {
        "candidate": item,
        "estimator": model,
        "fit_seconds": round(float(fit_seconds), 3),
        "train_metrics": train_metrics,
        "validation_metrics": validation_metrics,
        "gap_macro_f1": float(train_metrics["macro_f1"] - validation_metrics["macro_f1"]),
        "val_predictions": np.asarray(val_pred, dtype=str),
        "val_predictions_digest": digest(np.asarray(val_pred, dtype=str)),
        "probability": probability,
    }


def row_for(candidate: config.Candidate, result: dict[str, Any]) -> dict[str, Any]:
    return {
        "candidate_id": candidate.id,
        "family": candidate.family,
        "changed_factor": candidate.changed_factor,
        "kernel": candidate.kernel,
        "C": candidate.C,
        "gamma": candidate.gamma,
        "class_weight": candidate.class_weight,
        "control": candidate.control,
        "order": candidate.order,
        "train_accuracy": float(result["train_metrics"]["accuracy"]),
        "train_macro_f1": float(result["train_metrics"]["macro_f1"]),
        "val_accuracy": float(result["validation_metrics"]["accuracy"]),
        "val_macro_f1": float(result["validation_metrics"]["macro_f1"]),
        "gap_macro_f1": float(result["gap_macro_f1"]),
        "fit_seconds": float(result["fit_seconds"]),
        "val_predictions_digest": result["val_predictions_digest"],
        "per_class": result["validation_metrics"]["per_class"],
        "status": "COMPLETE (pending review)",
    }


def select_best(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        raise ValueError("no candidates")
    return max(
        rows,
        key=lambda row: (
            float(row["val_macro_f1"]),
            float(row["val_accuracy"]),
            -float(row["C"]),
        ),
    )


def comparison_document(
    rows: list[dict[str, Any]],
    control: dict[str, Any],
    winner: dict[str, Any],
) -> dict[str, Any]:
    delta = float(winner["val_macro_f1"] - control["val_macro_f1"])
    gap_delta = float(winner["gap_macro_f1"] - control["gap_macro_f1"])
    material = delta >= config.MATERIALITY_THRESHOLD
    stability_ok = gap_delta <= config.MAX_GAP_INCREASE
    promote = bool(material and stability_ok)
    top = sorted(
        rows,
        key=lambda row: (
            -float(row["val_macro_f1"]),
            -float(row["val_accuracy"]),
            float(row["C"]),
        ),
    )[:10]
    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "selection_metric": config.SELECTION_METRIC,
        "tie_break": config.SELECTION_TIE_BREAK,
        "control": control,
        "winner": winner,
        "delta_macro_f1": delta,
        "delta_accuracy": float(winner["val_accuracy"] - control["val_accuracy"]),
        "gap_delta_macro_f1": gap_delta,
        "materiality_threshold": config.MATERIALITY_THRESHOLD,
        "materiality_decision": config.MATERIALITY_DECISION,
        "max_gap_increase": config.MAX_GAP_INCREASE,
        "materially_better": bool(material),
        "stability_ok": bool(stability_ok),
        "promote": promote,
        "no_improvement": not promote,
        "top_10": top,
        "candidate_count": len(rows),
    }


def fit_probability_winner(
    item: config.Candidate,
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
) -> dict[str, Any]:
    result = fit_candidate(
        item, x_train, y_train, x_val, y_val, probability=True
    )
    estimator = result["estimator"]
    probabilities = np.asarray(estimator.predict_proba(x_val), dtype=np.float64)
    confidence = probabilities.max(axis=1)
    correct = np.asarray(result["val_predictions"], dtype=str) == np.asarray(y_val, dtype=str)
    threshold = metrics.threshold_document(confidence, correct)
    result["probabilities"] = probabilities
    result["confidence"] = confidence
    result["threshold"] = threshold
    return result

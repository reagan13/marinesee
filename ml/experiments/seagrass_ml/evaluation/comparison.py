"""Validation-only candidate comparison, error analysis, and selection."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

import numpy as np
from sklearn.metrics import confusion_matrix

from ml.experiments.seagrass_ml.svm.metrics import metric_document, threshold_document

from . import config
from .data import CandidateEvidence, load_candidate


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def recorded_runtime_seconds(record: dict[str, Any]) -> float | None:
    start = _parse_time(record.get("started_at"))
    finish = _parse_time(record.get("finished_at"))
    if start is None or finish is None:
        return None
    return max(0.0, (finish - start).total_seconds())


def _per_class(metrics: dict[str, Any]) -> dict[str, Any]:
    return {
        label: {
            "precision": float(metrics["per_class"][label]["precision"]),
            "recall": float(metrics["per_class"][label]["recall"]),
            "f1": float(metrics["per_class"][label]["f1"]),
            "support": int(metrics["per_class"][label]["support"]),
        }
        for label in config.EXPECTED_LABELS
    }


def _confusion(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, Any]:
    matrix = confusion_matrix(y_true, y_pred, labels=list(config.EXPECTED_LABELS))
    return {
        "labels": list(config.EXPECTED_LABELS),
        "matrix": matrix.astype(int).tolist(),
    }


def _top_confusions(confusion: dict[str, Any], limit: int = 5) -> list[dict[str, Any]]:
    labels = confusion["labels"]
    matrix = confusion["matrix"]
    pairs: list[dict[str, Any]] = []
    for true_index, true_label in enumerate(labels):
        for pred_index, pred_label in enumerate(labels):
            count = int(matrix[true_index][pred_index])
            if true_index == pred_index or count == 0:
                continue
            pairs.append({"true": true_label, "predicted": pred_label, "count": count})
    return sorted(pairs, key=lambda item: (-item["count"], item["true"], item["predicted"]))[:limit]


def _error_slices(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    confidence: np.ndarray | None,
    threshold: float | None,
) -> dict[str, Any]:
    correct = y_true == y_pred
    document: dict[str, Any] = {
        "errors": int((~correct).sum()),
        "false_negatives_by_class": {
            label: int(((y_true == label) & (y_pred != label)).sum())
            for label in config.EXPECTED_LABELS
        },
        "false_positives_by_class": {
            label: int(((y_true != label) & (y_pred == label)).sum())
            for label in config.EXPECTED_LABELS
        },
    }
    if confidence is None or threshold is None:
        document["confidence"] = None
        return document
    accepted = confidence >= threshold
    accepted_errors = accepted & ~correct
    document["confidence"] = {
        "threshold": float(threshold),
        "mean_confidence_correct": float(confidence[correct].mean()) if correct.any() else None,
        "mean_confidence_wrong": float(confidence[~correct].mean()) if (~correct).any() else None,
        "accepted": int(accepted.sum()),
        "coverage": float(accepted.mean()),
        "accepted_accuracy": float(correct[accepted].mean()) if accepted.any() else None,
        "accepted_errors": int(accepted_errors.sum()),
        "accepted_error_examples": [
            {
                "true": str(y_true[index]),
                "predicted": str(y_pred[index]),
                "confidence": float(confidence[index]),
            }
            for index in np.flatnonzero(accepted_errors)[:10]
        ],
    }
    return document


def _model_probability(model: Any) -> bool:
    return hasattr(model, "predict_proba")


def evaluate_candidate(
    evidence: CandidateEvidence,
    x_val: np.ndarray,
    y_val: np.ndarray,
) -> dict[str, Any]:
    model = evidence.model
    started = time.perf_counter()
    predictions = np.asarray(model.predict(x_val), dtype=str)
    inference_ms = (time.perf_counter() - started) * 1000.0
    computed = metric_document(y_val, predictions)
    confusion = _confusion(y_val, predictions)
    record_metrics = evidence.record.get("validation_metrics", {})
    flags = list(evidence.flags)
    if abs(float(record_metrics.get("accuracy", -1.0)) - computed["accuracy"]) > 1e-12:
        flags.append("model validation accuracy does not match the run record")
    if abs(float(record_metrics.get("macro_f1", -1.0)) - computed["macro_f1"]) > 1e-12:
        flags.append("model validation macro F1 does not match the run record")
    if record_metrics.get("per_class") is not None and _per_class(record_metrics) != _per_class(computed):
        flags.append("model per-class metrics do not match the run record")
    if _model_probability(model) != evidence.definition.has_probability:
        flags.append("probability capability does not match the declaration")

    confidence: np.ndarray | None = None
    threshold: float | None = None
    threshold_check: dict[str, Any] | None = None
    if _model_probability(model):
        probabilities = np.asarray(model.predict_proba(x_val), dtype=float)
        confidence = probabilities.max(axis=1)
        correct = y_val == predictions
        chosen = threshold_document(confidence, correct)
        threshold = float(chosen["retake_threshold"])
        threshold_check = chosen
        expected = evidence.record.get("threshold")
        if expected is not None and abs(float(expected) - threshold) > 1e-12:
            flags.append("recomputed threshold does not match the phase artifact")

    train_metrics = evidence.record.get("train_metrics", {})
    train_macro = float(train_metrics.get("macro_f1", 0.0))
    gap = train_macro - computed["macro_f1"]
    normalized = {
        "accuracy": computed["accuracy"],
        "macro_f1": computed["macro_f1"],
        "per_class": _per_class(computed),
        "labels": computed["labels"],
    }
    return {
        "id": evidence.definition.id,
        "phase": evidence.definition.phase,
        "condition_id": evidence.definition.condition_id,
        "feature_version": evidence.definition.feature_version,
        "changed_factors": evidence.definition.changed_factors,
        "has_probability": evidence.definition.has_probability,
        "order": evidence.definition.order,
        "manifest_sha256": evidence.record.get("manifest_sha256"),
        "split_fingerprint": evidence.record.get("split_fingerprint"),
        "seed": evidence.record.get("seed"),
        "validation": normalized,
        "train": {
            "accuracy": float(train_metrics.get("accuracy", 0.0)),
            "macro_f1": train_macro,
        },
        "train_val_gap_macro_f1": gap,
        "confusion": confusion,
        "top_confusions": _top_confusions(confusion),
        "errors": _error_slices(y_val, predictions, confidence, threshold),
        "threshold": threshold_check,
        "runtime": {
            "recorded_wall_seconds": recorded_runtime_seconds(evidence.record),
            "validation_inference_ms": inference_ms,
            "note": "record wall time is coarse (whole seconds); inference time is local wall time",
        },
        "artifacts": {
            "run_record": str(evidence.definition.record_path),
            "model": str(evidence.definition.model_path),
            "run_record_sha256": evidence.record_sha256,
            "model_sha256": evidence.model_sha256,
        },
        "test_access": evidence.record.get("test_access", {}),
        "flags": flags,
    }


def rank_candidates(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        rows,
        key=lambda row: (
            -float(row["validation"]["macro_f1"]),
            -float(row["validation"]["accuracy"]),
            int(row["changed_factors"]),
            0 if bool(row["has_probability"]) else 1,
            -int(row["order"]),
        ),
    )


def delta_document(rows: list[dict[str, Any]]) -> dict[str, Any]:
    control = next(row for row in rows if row["id"] == config.CONTROL_ID)
    return {
        "control": config.CONTROL_ID,
        "threshold": config.MATERIALITY_THRESHOLD,
        "rows": [
            {
                "id": row["id"],
                "delta_macro_f1": float(row["validation"]["macro_f1"])
                - float(control["validation"]["macro_f1"]),
                "delta_accuracy": float(row["validation"]["accuracy"])
                - float(control["validation"]["accuracy"]),
                "material": (
                    float(row["validation"]["macro_f1"])
                    - float(control["validation"]["macro_f1"])
                )
                >= config.MATERIALITY_THRESHOLD,
            }
            for row in rows
        ],
    }


def build_comparison() -> dict[str, Any]:
    from .data import load_validation_bundle

    bundle = load_validation_bundle()
    evidence = [load_candidate(item) for item in config.CANDIDATES]
    rows = [evaluate_candidate(item, bundle.x_val, bundle.y_val) for item in evidence]
    ranked = rank_candidates(rows)
    selected = ranked[0]
    return {
        **config.comparison_document(),
        "created_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "validation_counts": bundle.counts,
        "provenance": bundle.provenance,
        "candidates": rows,
        "ranking": [row["id"] for row in ranked],
        "selected": selected["id"],
        "selected_justification": (
            "All four approved winners are validation-equivalent controls. "
            "The documented tie-break prefers the configuration with no changed "
            "factors, a probability-enabled artifact for the validation-frozen "
            "threshold, and the later approved phase order."
        ),
        "deltas": delta_document(rows),
        "stability": {
            "declared": False,
            "reason": "No multi-seed or repeated-run stability check was declared in advance.",
            "deterministic_repeat_check": "Model predictions are deterministic for a fixed artifact and validation matrix.",
        },
    }

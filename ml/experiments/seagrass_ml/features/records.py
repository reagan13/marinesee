"""Records for Phase 4 candidate runs (D-012: no test metrics or test access)."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from typing import Any

from . import config
from .data import FeatureBundle


def _gap(result: dict[str, Any]) -> float:
    return float(result["train_metrics"]["macro_f1"]) - float(result["validation_metrics"]["macro_f1"])


def known_limitations(condition: config.FeatureCondition) -> list[str]:
    limits = [
        "Validation-only experiment; the test split is locked (D-012/D-014).",
        "The +0.005 materiality threshold is provisional (D-008 OPEN).",
        "Local-only dataset (D-004) and eight trainable classes; thalassia_hemprichii is held out.",
        "Handcrafted features only; no learned or deep representation.",
    ]
    if condition.transform == "slice":
        limits.append("Group ablation can remove complementary signal; the result is not a causal claim.")
    if condition.transform == "select":
        limits.append("SelectKBest is supervised by train labels and can overfit minority classes.")
    if condition.transform == "pca":
        limits.append("PCA is unsupervised and may mix color, texture, and shape information.")
    if condition.source == "v4_morph":
        limits.append("Morphology depends on the green-mask fallback; brown or pale blades can degrade it.")
    if condition.source == "v3_masked_bg":
        limits.append("Border-median background fill is a heuristic and can introduce edge artifacts.")
    return limits


def copy_plan_summary(bundle: FeatureBundle) -> dict[str, Any]:
    return {
        "augmentation_control": config.AUGMENTATION_CONTROL,
        "real_total": bundle.counts["train_real"],
        "augmented_total": bundle.counts["a2_copies"],
        "train_total": bundle.counts["train_augmented"],
        "real_by_class": bundle.counts["train_real_by_class"],
        "augmented_by_class": bundle.counts["train_augmented_by_class"],
        "max_extra_copies_per_photo": 3,
    }


def counts_document(bundle: FeatureBundle) -> dict[str, Any]:
    return {
        "real_total": bundle.counts["train_real"],
        "augmented_total": bundle.counts["a2_copies"],
        "train_total": bundle.counts["train_augmented"],
        "val_total": bundle.counts["val"],
        "test_total_counted": bundle.counts["test"],
        "test_total_loaded": 0,
        "real_by_class": bundle.counts["train_real_by_class"],
        "val_by_class": bundle.counts["val_by_class"],
    }


def metrics_document(
    condition: config.FeatureCondition,
    result: dict[str, Any],
    bundle: FeatureBundle,
    *,
    experiment_id: str,
    date: str,
    started_at: str,
    finished_at: str,
    environment: dict[str, str],
    feature_spec_path: str,
) -> dict[str, Any]:
    return {
        "schema_version": config.SCHEMA_VERSION,
        "experiment_id": experiment_id,
        "condition_id": condition.id,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "date": date,
        "started_at": started_at,
        "finished_at": finished_at,
        "feature_version": condition.feature_version,
        "feature_length": int(result["feature_spec"]["model_input_length"]),
        "feature_spec_path": feature_spec_path,
        "seed": config.SEED,
        "best_params": config.BEST_PARAMS,
        "class_weight": config.CLASS_WEIGHT,
        "condition_config": asdict(condition),
        "counts": counts_document(bundle),
        "validation_metrics": result["validation_metrics"],
        "train_metrics": result["train_metrics"],
        "confusion_matrix_val": result["confusion_matrix_val"],
        "labels": result["labels"],
        "train_val_gap_macro_f1": _gap(result),
        "feature_spec": result["feature_spec"],
        "source_val_features_digest": result["source_val_features_digest"],
        "transformed_val_features_digest": result["transformed_val_features_digest"],
        "environment": environment,
        "test_access": dict(config.TEST_ACCESS),
        "status": "COMPLETE (pending review)",
        "known_limitations": known_limitations(condition),
    }


def run_record_document(
    condition: config.FeatureCondition,
    result: dict[str, Any],
    bundle: FeatureBundle,
    *,
    run_id: str,
    experiment_id: str,
    date: str,
    started_at: str,
    finished_at: str,
    elapsed_seconds: float,
    commit: str,
    data_root: str,
    command: str,
    environment: dict[str, str],
    model_path: str,
    metrics_path: str,
    run_record_path: str,
    feature_spec_path: str,
) -> dict[str, Any]:
    return {
        "schema_version": config.SCHEMA_VERSION,
        "experiment_id": experiment_id,
        "condition_id": condition.id,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "date": date,
        "recorded_at": finished_at,
        "started_at": started_at,
        "finished_at": finished_at,
        "run_id": run_id,
        "commit": commit,
        "data_root": data_root,
        "manifest_sha256": bundle.manifest_sha256,
        "split_fingerprint": bundle.split_fingerprint,
        "seed": config.SEED,
        "feature_version": condition.feature_version,
        "feature_length": int(result["feature_spec"]["model_input_length"]),
        "test_access_decision": config.TEST_ACCESS["decision"],
        "config": {
            "condition": asdict(condition),
            "best_params": config.BEST_PARAMS,
            "class_weight": config.CLASS_WEIGHT,
            "image_size": config.IMAGE_SIZE,
            "augmentation_control": config.AUGMENTATION_CONTROL,
            "seed": config.SEED,
            "tuning_metric": "val_macro_f1",
            "probability": config.PROBABILITY,
            "materiality_threshold": config.MATERIALITY_THRESHOLD,
            "materiality_decision": config.MATERIALITY_DECISION,
            "decision_record": config.DECISION_RECORD,
        },
        "changed_factor": condition.changed_factor,
        "control_id": config.CONTROL_ID,
        "command": command,
        "environment": environment,
        "counts": counts_document(bundle),
        "copy_plan_summary": copy_plan_summary(bundle),
        "validation_metrics": result["validation_metrics"],
        "train_metrics": result["train_metrics"],
        "confusion_matrix_val": result["confusion_matrix_val"],
        "train_val_gap_macro_f1": _gap(result),
        "feature_spec": result["feature_spec"],
        "feature_spec_path": feature_spec_path,
        "source_val_features_digest": result["source_val_features_digest"],
        "transformed_val_features_digest": result["transformed_val_features_digest"],
        "checks": {},
        "test_access": dict(config.TEST_ACCESS),
        "model_path": model_path,
        "runtime": {
            "fit_seconds": float(result["fit_seconds"]),
            "elapsed_seconds": round(float(elapsed_seconds), 1),
        },
        "artifacts": {
            "model": model_path,
            "metrics": metrics_path,
            "run_record": run_record_path,
            "feature_spec": feature_spec_path,
        },
        "known_limitations": known_limitations(condition),
        "status": "COMPLETE (pending review)",
        "recommended_next_action": "review",
    }


def manifest_binding(
    binding: dict[str, Any], data_root: str, commit: str, cache_info: dict[str, Any]
) -> dict[str, Any]:
    return {
        "phase": config.PHASE,
        "owner": config.OWNER,
        "decision": config.DECISION_RECORD,
        "manifest_path": binding["manifest_path"],
        "data_root": data_root,
        "commit": commit,
        "manifest_sha256": binding["manifest"]["manifest_sha256"],
        "split_fingerprint": binding["manifest"]["split_fingerprint"],
        "counts": binding["counts"],
        "order_replay": binding["order_replay"],
        "test_rows_counted": binding["test_rows_counted"],
        "test_rows_loaded": 0,
        "phase3_cache": str(config.PHASE3_CACHE),
        "phase4_cache": cache_info.get("path", ""),
    }


def control_reference() -> dict[str, Any]:
    return {
        "control_id": config.CONTROL_ID,
        "augmentation_control": config.AUGMENTATION_CONTROL,
        "phase3_condition": "A2_current",
        "phase3_model": str(config.PHASE3_A2_MODEL),
        "phase3_metrics": str(config.PHASE3_A2_METRICS),
        "reference_val_accuracy": config.PHASE3_A2_VAL_ACCURACY,
        "reference_val_macro_f1": config.PHASE3_A2_VAL_MACRO_F1,
    }


def timestamp_fields(started: datetime, finished: datetime) -> dict[str, Any]:
    return {
        "started_at": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "finished_at": finished.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "date": finished.strftime("%Y-%m-%d"),
        "elapsed_seconds": round((finished - started).total_seconds(), 1),
    }

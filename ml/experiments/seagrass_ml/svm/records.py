"""Phase 5 records: validation-only, no test metrics, full declared grid."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from . import config
from .data import Bundle

FEATURE_SPEC = {
    "version": "v3",
    "source_version": "v3",
    "base_version": "v3",
    "length": 156,
    "indices": list(range(156)),
    "model_input_length": 156,
    "input": "plant crop, then 256px RGB",
    "transform": "identity",
    "color": "hsv_hist_16x3 frame + hsv_hist_16x3 plant pixels + hsv mean/std plant pixels",
    "texture": "glcm_128px_32lv_d1_d2_d4_6props_angle_mean_and_range",
    "shape": "v2 plant-mask blobs and blade width, plus max width, base width, tip width, taper, endpoint count, circularity, and axis lengths",
    "glcm_size": 128,
    "groups": {
        "color": [0, 102],
        "texture": [102, 138],
        "shape_v2": [138, 148],
        "blade_tip": [148, 156],
        "shape_combined": [138, 156],
    },
    "no_learned_representation": True,
}


def counts_document(bundle: Bundle) -> dict[str, Any]:
    return {
        **bundle.counts,
        "test_rows_counted": bundle.counts["test_counted"],
        "test_rows_loaded": 0,
    }


def known_limitations(item: config.Candidate) -> list[str]:
    limits = [
        "Validation-only experiment; the test split is locked (D-012/D-015).",
        "The +0.005 materiality threshold is provisional (D-008 OPEN).",
        "Local-only dataset (D-004) and eight trainable classes; thalassia_hemprichii is held out.",
        "Features are fixed at the approved v3 representation; no feature change is evaluated.",
        "Search used probability=False; only the winner was re-fit with probability=True.",
    ]
    if item.kernel == "rbf" and item.C >= 100:
        limits.append("High C can memorize the training split; the train/validation gap is reported.")
    if item.kernel == "rbf" and item.C <= 1:
        limits.append("Low C can underfit the training split.")
    if item.kernel == "linear":
        limits.append("The linear kernel cannot represent the same nonlinear boundaries as RBF.")
    if item.class_weight == "balanced":
        limits.append("Class weights interact with C and gamma and can change minority-class recall.")
    return limits


def run_record_document(
    item: config.Candidate,
    row: dict[str, Any],
    bundle: Bundle,
    *,
    run_id: str,
    experiment_id: str,
    date: str,
    started_at: str,
    finished_at: str,
    commit: str,
    data_root: str,
    command: str,
    environment: dict[str, str],
    model_path: str | None,
    metrics_path: str,
    artifacts: dict[str, str],
    probability: bool = False,
    threshold: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "schema_version": config.SCHEMA_VERSION,
        "experiment_id": experiment_id,
        "candidate_id": item.id,
        "control_id": config.CONTROL_ID,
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
        "feature_version": config.FEATURE_VERSION,
        "feature_length": config.FEATURE_LENGTH,
        "test_access_decision": config.TEST_ACCESS["decision"],
        "test_access": dict(config.TEST_ACCESS),
        "config": {
            "candidate": asdict(item),
            "best_params": item.params,
            "probability": probability,
            "image_size": config.IMAGE_SIZE,
            "augmentation_control": config.AUGMENTATION_CONTROL,
            "tuning_metric": config.SELECTION_METRIC,
            "tie_break": config.SELECTION_TIE_BREAK,
            "materiality_threshold": config.MATERIALITY_THRESHOLD,
            "materiality_decision": config.MATERIALITY_DECISION,
            "decision_record": config.DECISION_RECORD,
        },
        "family": item.family,
        "changed_factor": item.changed_factor,
        "counts": counts_document(bundle),
        "train_metrics": {
            "accuracy": row["train_accuracy"],
            "macro_f1": row["train_macro_f1"],
        },
        "validation_metrics": {
            "accuracy": row["val_accuracy"],
            "macro_f1": row["val_macro_f1"],
        },
        "per_class_validation": row.get("per_class", {}),
        "train_val_gap_macro_f1": row["gap_macro_f1"],
        "feature_spec": FEATURE_SPEC,
        "model_path": model_path,
        "metrics_path": metrics_path,
        "artifacts": artifacts,
        "runtime": {"fit_seconds": row["fit_seconds"]},
        "environment": environment,
        "known_limitations": known_limitations(item),
        "status": "COMPLETE (pending review)",
        "recommended_next_action": "Await orchestrator review; do not promote before approval.",
    }


def metrics_document(
    item: config.Candidate,
    row: dict[str, Any],
    bundle: Bundle,
    *,
    experiment_id: str,
    date: str,
    started_at: str,
    finished_at: str,
    environment: dict[str, str],
    feature_spec_path: str,
    probability: bool = False,
    threshold: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "schema_version": config.SCHEMA_VERSION,
        "experiment_id": experiment_id,
        "candidate_id": item.id,
        "control_id": config.CONTROL_ID,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "date": date,
        "started_at": started_at,
        "finished_at": finished_at,
        "feature_version": config.FEATURE_VERSION,
        "feature_length": config.FEATURE_LENGTH,
        "feature_spec_path": feature_spec_path,
        "seed": config.SEED,
        "kernel": item.kernel,
        "C": item.C,
        "gamma": item.gamma,
        "class_weight": item.class_weight,
        "probability": probability,
        "counts": counts_document(bundle),
        "train_metrics": {
            "accuracy": row["train_accuracy"],
            "macro_f1": row["train_macro_f1"],
        },
        "validation_metrics": {
            "accuracy": row["val_accuracy"],
            "macro_f1": row["val_macro_f1"],
        },
        "per_class_validation": row.get("per_class", {}),
        "train_val_gap_macro_f1": row["gap_macro_f1"],
        "threshold": threshold,
        "feature_spec": FEATURE_SPEC,
        "environment": environment,
        "test_access": dict(config.TEST_ACCESS),
        "status": "COMPLETE (pending review)",
        "known_limitations": known_limitations(item),
    }


def search_results_document(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "selection_metric": config.SELECTION_METRIC,
        "tie_break": config.SELECTION_TIE_BREAK,
        "candidate_count": len(rows),
        "test_access": dict(config.TEST_ACCESS),
        "rows": sorted(rows, key=lambda row: row["order"]),
    }


def manifest_binding(bundle: Bundle) -> dict[str, Any]:
    return {
        "manifest_sha256": bundle.manifest_sha256,
        "split_fingerprint": bundle.split_fingerprint,
        "seed": bundle.seed,
        "image_size": bundle.image_size,
        "feature_version": bundle.feature_version,
        "feature_length": bundle.feature_length,
        "counts": counts_document(bundle),
        "provenance": bundle.provenance,
        "phase4_cache": str(config.PHASE4_CACHE),
        "test_access": dict(config.TEST_ACCESS),
    }

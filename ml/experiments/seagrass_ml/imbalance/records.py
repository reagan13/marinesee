"""Phase-scoped run-record, metrics and comparison builders (D-012).

No builder emits test metrics, test accuracy, or a test confusion matrix; the
`test_access` object records that the split stayed locked.
"""

from __future__ import annotations

from typing import Any

from ml.src.dataset_contract import TRAINABLE_SPECIES

from . import config
from .config import Condition


def experiment_id(condition_id: str) -> str:
    return f"P2-{condition_id}"


def _counts_from_bundle(bundle) -> dict[str, Any]:
    return {
        "real_by_class": bundle.counts.get("real_by_class", {}),
        "base_augmented_by_class": bundle.counts.get("base_augmented_by_class", {}),
        "base_extra_by_class": bundle.counts.get("base_extra_by_class", {}),
        "target_extra_by_class": bundle.counts.get("target_extra_by_class", {}),
        "val_by_class": bundle.counts.get("val_by_class", {}),
    }


def build_manifest_binding(binding: dict[str, Any]) -> dict[str, Any]:
    manifest = binding["manifest"]
    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "manifest_path": binding["manifest_path"],
        "data_root": binding["data_root"],
        "expected_manifest_sha256": config.EXPECTED_MANIFEST_SHA256,
        "observed_manifest_sha256": manifest["manifest_sha256"],
        "manifest_hash_match": manifest["manifest_sha256"] == config.EXPECTED_MANIFEST_SHA256,
        "expected_split_fingerprint": config.EXPECTED_SPLIT_FINGERPRINT,
        "observed_split_fingerprint": manifest["split_fingerprint"],
        "split_fingerprint_match": manifest["split_fingerprint"] == config.EXPECTED_SPLIT_FINGERPRINT,
        "counts": binding["counts"],
        "train_real_by_class": binding["train_by_class"],
        "val_by_class": binding["val_by_class"],
        "test_by_class": binding["test_by_class"],
        "test_rows_counted": binding["test_rows_counted"],
        "test_rows_loaded": binding["test_rows_loaded"],
        "test_note": config.TEST_ACCESS["note"],
        "selection_rule": "decision == 'selected' and split in {'train','val'}",
        "order_replay": binding["order_replay"],
    }


def build_condition_metrics(
    condition: Condition,
    bundle,
    treatment,
    evaluation: dict,
    timestamps: dict[str, str],
) -> dict[str, Any]:
    class_weight = treatment.class_weight
    if isinstance(class_weight, dict):
        class_weight_out: Any = {k: float(v) for k, v in class_weight.items()}
    else:
        class_weight_out = class_weight
    return {
        "schema_version": config.SCHEMA_VERSION,
        "condition_id": condition.id,
        "experiment_id": experiment_id(condition.id),
        "phase": config.PHASE,
        "owner": config.OWNER,
        "date": timestamps["date"],
        "started_at": timestamps["started_at"],
        "finished_at": timestamps["finished_at"],
        "feature_version": bundle.feature_version,
        "feature_length": config.FEATURE_LENGTH,
        "seed": config.SEED,
        "best_params": evaluation["params"],
        "class_weight": class_weight_out,
        "imbalance_treatment": treatment.details,
        "counts_before": treatment.counts_before,
        "counts_after": treatment.counts_after,
        "train_metrics": evaluation["train"]["metrics"],
        "validation_metrics": evaluation["val"]["metrics"],
        "confusion_matrix_val": evaluation["val"]["confusion_matrix"],
        "confusion_labels": list(TRAINABLE_SPECIES),
        "train_val_gap_macro_f1": evaluation["train_val_gap_macro_f1"],
        "fit_seconds": evaluation["fit_seconds"],
        "test_access": dict(config.TEST_ACCESS),
        "phase1_reference": {
            "val_accuracy": config.PHASE1_REFERENCE_ACCURACY,
            "val_macro_f1": config.PHASE1_REFERENCE_MACRO_F1,
        },
    }


def build_run_record(
    *,
    condition: Condition,
    bundle,
    treatment,
    evaluation: dict,
    timestamps: dict[str, str],
    run_id: str,
    git: dict[str, str],
    environment: dict[str, str],
    command: str,
    artifact_paths: dict[str, str],
    manifest: dict[str, Any],
    manifest_counts: dict[str, Any],
    c2_check: dict[str, Any] | None,
) -> dict[str, Any]:
    class_weight = treatment.class_weight
    if isinstance(class_weight, dict):
        class_weight_out: Any = {k: float(v) for k, v in class_weight.items()}
    else:
        class_weight_out = class_weight
    base = bundle.counts.get("base_augmented_by_class", {})
    extra = bundle.counts.get("target_extra_by_class", {}) if condition.kind == "targeted_aug" else {}
    treated = treatment.counts_after
    record = {
        "schema_version": config.SCHEMA_VERSION,
        "experiment_id": experiment_id(condition.id),
        "condition_id": condition.id,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "date": timestamps["date"],
        "recorded_at": timestamps["finished_at"],
        "started_at": timestamps["started_at"],
        "finished_at": timestamps["finished_at"],
        "run_id": run_id,
        "commit": git.get("commit", ""),
        "data_root": str(manifest["data_root"]),
        "manifest_sha256": manifest["manifest_sha256"],
        "split_fingerprint": manifest["split_fingerprint"],
        "manifest_path": str(config.DEFAULT_MANIFEST),
        "seed": config.SEED,
        "feature_version": bundle.feature_version,
        "feature_length": config.FEATURE_LENGTH,
        "test_access_decision": config.TEST_ACCESS["decision"],
        "config": {
            "best_params": evaluation["params"],
            "max_per_class": config.MAX_PER_CLASS,
            "variant": config.VARIANT,
            "image_size": config.IMAGE_SIZE,
            "tuning_metric": "val_macro_f1",
            "augment": _augment_spec(),
            "random_state": config.RANDOM_STATE,
            "probability": config.PROBABILITY,
            "imbalance_treatment": {
                "kind": condition.kind,
                "class_weight": class_weight_out,
                "details": treatment.details,
            },
        },
        "changed_factor": condition.changed_factor,
        "control_id": config.CONTROL_ID,
        "command": command,
        "environment": environment,
        "counts": {
            **manifest_counts,
            "train_real_by_class": bundle.counts.get("real_by_class", {}),
            "val_by_class": bundle.counts.get("val_by_class", {}),
            "test_rows_counted": len([r for r in manifest["files"] if r["decision"] == "selected" and r["split"] == "test"]),
        },
        "real_vs_treated_train_counts": {
            "real": int(sum(bundle.counts.get("real_by_class", {}).values())),
            "real_by_class": bundle.counts.get("real_by_class", {}),
            "base_augmented": int(sum(base.values())),
            "base_augmented_by_class": base,
            "extra": int(sum(extra.values())),
            "extra_by_class": extra,
            "treated_total": int(sum(treated.values())),
            "treated_by_class": treated,
            "images_augmented": int(treatment.details.get("images_augmented", 0)),
            "duplicated_by_class": {
                slug: int(item.get("duplicated", 0))
                for slug, item in treatment.details.get("per_class", {}).items()
            },
            "undersampled_by_class": {
                slug: int(item.get("undersampled", 0))
                for slug, item in treatment.details.get("per_class", {}).items()
            },
        },
        "validation_metrics": evaluation["val"]["metrics"],
        "train_metrics": evaluation["train"]["metrics"],
        "confusion_matrix_val": evaluation["val"]["confusion_matrix"],
        "confusion_labels": list(TRAINABLE_SPECIES),
        "train_val_gap_macro_f1": evaluation["train_val_gap_macro_f1"],
        "test_access": dict(config.TEST_ACCESS),
        "schema_decision": "D-012 phase-scoped run record; no test metrics by design",
        "runtime": {
            "fit_seconds": evaluation["fit_seconds"],
            "elapsed_seconds": timestamps["elapsed_seconds"],
        },
        "artifacts": artifact_paths,
        "known_limitations": [
            "Validation-only selection; test split remains locked (D-011/D-012).",
            "Local dataset root; not the Drive-full dataset (D-004).",
            "Thalassia hemprichii held out; eight-class result (D-001).",
            "halophila_minor validation support is small (3 photos), so its F1 is unstable.",
            "Near-duplicate cross-split risk exists; no split change (D-003 open).",
            "Materiality threshold uses D-008, which is OPEN (proposed default).",
        ],
        "acceptance_status": "PENDING_REVIEW",
        "recommended_next_action": "Orchestrator review of Phase 2 evidence; test scoring deferred to Phase 6.",
    }
    if c2_check is not None:
        record["reproduction_check"] = c2_check
    return record


def _augment_spec() -> dict[str, Any]:
    from ml.src.augment import AUGMENT_SPEC

    return AUGMENT_SPEC


def build_comparison(
    results: dict[str, dict[str, Any]],
    reference: dict[str, Any],
) -> dict[str, Any]:
    control = results[config.CONTROL_ID]
    control_f1 = control["metrics"]["validation_metrics"]["macro_f1"]
    control_acc = control["metrics"]["validation_metrics"]["accuracy"]
    rows: dict[str, Any] = {}
    for cid, item in results.items():
        val = item["metrics"]["validation_metrics"]
        rows[cid] = {
            "condition_id": cid,
            "changed_factor": item["condition"].changed_factor,
            "val_accuracy": val["accuracy"],
            "val_macro_f1": val["macro_f1"],
            "delta_vs_control_macro_f1": val["macro_f1"] - control_f1,
            "delta_vs_control_accuracy": val["accuracy"] - control_acc,
            "delta_vs_phase1_balanced_macro_f1": val["macro_f1"] - reference["val_macro_f1"],
            "delta_vs_phase1_balanced_accuracy": val["accuracy"] - reference["val_accuracy"],
            "per_class_f1": {slug: item["metrics"]["validation_metrics"]["per_class"][slug]["f1"] for slug in TRAINABLE_SPECIES},
            "per_class_support": {slug: item["metrics"]["validation_metrics"]["per_class"][slug]["support"] for slug in TRAINABLE_SPECIES},
            "train_val_gap_macro_f1": item["evaluation"]["train_val_gap_macro_f1"],
            "counts_before": item["treatment"].counts_before,
            "counts_after": item["treatment"].counts_after,
            "fit_seconds": item["evaluation"]["fit_seconds"],
            "materiality_pass_vs_control": (val["macro_f1"] - control_f1) >= config.MATERIALITY_THRESHOLD,
        }
    winner_id = max(rows, key=lambda cid: (rows[cid]["val_macro_f1"], rows[cid]["val_accuracy"]))
    winner_delta = rows[winner_id]["delta_vs_control_macro_f1"]
    promote = winner_id != config.CONTROL_ID and winner_delta >= config.MATERIALITY_THRESHOLD
    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "control_id": config.CONTROL_ID,
        "phase1_balanced_reference": {
            "path": reference["path"],
            "val_accuracy": reference["val_accuracy"],
            "val_macro_f1": reference["val_macro_f1"],
        },
        "materiality_threshold": config.MATERIALITY_THRESHOLD,
        "materiality_source": config.MATERIALITY_DECISION,
        "winner": winner_id,
        "winner_delta_vs_control_macro_f1": winner_delta,
        "promote": promote,
        "no_improvement": not promote,
        "recommendation": (
            f"promote {winner_id}" if promote else "no improvement (winner does not beat control by +0.005)"
        ),
        "conditions": rows,
    }

"""Phase 3 run-record, metrics, copy-plan and binding builders (D-012/D-013).

No builder emits a test metric, test accuracy, or test confusion matrix.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from ml.src.dataset_contract import TRAINABLE_SPECIES

from . import config
from .config import Condition


def experiment_id(condition_id: str) -> str:
    return f"P3-{condition_id}"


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
        "test_access": dict(config.TEST_ACCESS),
        "test_note": "Test rows counted from the frozen manifest only; no test image opened.",
        "decisions_cited": ["D-012", "D-013"],
        "selection_rule": "decision == 'selected' and split in {'train','val'}",
        "order_replay": binding["order_replay"],
    }


def copy_plan_entries(
    condition: Condition, extra, train_rel_paths: list[str]
) -> list[dict[str, Any]]:
    return [
        {
            "condition": condition.id,
            "copy_index": index,
            "source_train_index": int(source),
            "source_rel_path": train_rel_paths[int(source)],
            "label": label,
            "kind": kind,
        }
        for index, ((source, kind, label)) in enumerate(
            zip(extra.source, extra.kind, extra.labels)
        )
    ]


def copy_plan_document(condition: Condition, entries: list[dict[str, Any]], info: Any) -> dict[str, Any]:
    from collections import Counter

    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "condition_id": condition.id,
        "family": condition.family,
        "seed": config.SEED,
        "source_split": "train",
        "max_copies_per_photo": condition.max_copies,
        "stop_count": info.stop,
        "requested_per_class": info.requested,
        "achieved_per_class": {key: int(value) for key, value in Counter(
            entry["label"] for entry in entries
        ).items()},
        "reachable_per_class": info.reachable,
        "copy_budget": info.budget,
        "kinds_by_copy": dict(sorted(Counter(entry["kind"] for entry in entries).items())),
        "test_access": dict(config.TEST_ACCESS),
        "copies": entries,
    }


def count_summary(bundle, condition: Condition, info: Any) -> dict[str, Any]:
    real = bundle.counts["real_by_class"]
    augmented = bundle.counts["extra_by_class"][condition.id]
    return {
        "real_total": int(sum(real.values())),
        "augmented_total": int(sum(augmented.values())),
        "train_total": int(sum(real.values()) + sum(augmented.values())),
        "real_by_class": real,
        "augmented_by_class": augmented,
        "total_by_class": {
            slug: int(real.get(slug, 0) + augmented.get(slug, 0)) for slug in TRAINABLE_SPECIES
        },
        "val_by_class": bundle.counts["val_by_class"],
        "test_rows_counted": config.EXPECTED_COUNTS["test"],
        "test_rows_loaded": 0,
        "requested_copies": info.requested,
        "achieved_copies": info.achieved,
        "reachable": info.reachable,
        "copy_budget": info.budget,
        "max_copies_per_photo": condition.max_copies,
    }


def families_document(condition: Condition) -> dict[str, Any]:
    return {
        "family": condition.family,
        "declared_kinds": list(condition.kinds),
        "geometric_kinds": list(config.GEOMETRIC_KINDS),
        "photometric_kinds": list(config.PHOTOMETRIC_KINDS),
        "photometric_factors": list(config.PHOTOMETRIC_FACTORS),
        "brightness_semantics": "HSV value scaling; hue unchanged; local implementation",
        "composition_rule": "3=2G+1P, 2=1G+1P, 1=alternate G/P by source order" if condition.family == "combined" else "n/a",
        "weak_classes": list(config.WEAK_CLASSES),
        "target_per_weak_class": config.TARGET_PER_WEAK_CLASS,
        "stop_rule": "ml.src.augment.augment_stop_count (median of larger classes, cap 200)",
        "assignment": "ml.src.augment round-robin, max 3 copies per train photo",
    }


def build_condition_metrics(
    *,
    condition: Condition,
    bundle,
    info: Any,
    evaluation: dict,
    timestamps: dict[str, str],
    model_path: str,
) -> dict[str, Any]:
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
        "class_weight": config.CLASS_WEIGHT,
        "condition_config": asdict(condition),
        "counts": count_summary(bundle, condition, info),
        "copy_plan_summary": {
            "stop": info.stop,
            "requested": info.requested,
            "achieved": info.achieved,
            "reachable": info.reachable,
            "budget": info.budget,
        },
        "train_metrics": evaluation["train"]["metrics"],
        "validation_metrics": evaluation["val"]["metrics"],
        "confusion_matrix_val": evaluation["val"]["confusion_matrix"],
        "confusion_labels": list(TRAINABLE_SPECIES),
        "train_val_gap_macro_f1": evaluation["train_val_gap_macro_f1"],
        "fit_seconds": evaluation["fit_seconds"],
        "model_path": model_path,
        "test_access": dict(config.TEST_ACCESS),
        "status": "COMPLETE (pending review)",
    }


def build_run_record(
    *,
    condition: Condition,
    bundle,
    binding: dict[str, Any],
    info: Any,
    evaluation: dict,
    timestamps: dict[str, str],
    run_id: str,
    git: dict[str, str],
    environment: dict[str, str],
    command: str,
    artifact_paths: dict[str, str],
    condition_checks: dict[str, Any],
) -> dict[str, Any]:
    return {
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
        "data_root": binding["data_root"],
        "manifest_sha256": binding["manifest"]["manifest_sha256"],
        "split_fingerprint": binding["manifest"]["split_fingerprint"],
        "seed": config.SEED,
        "feature_version": bundle.feature_version,
        "feature_length": config.FEATURE_LENGTH,
        "test_access_decision": config.TEST_ACCESS["decision"],
        "config": {
            "condition": asdict(condition),
            "best_params": evaluation["params"],
            "class_weight": config.CLASS_WEIGHT,
            "image_size": config.IMAGE_SIZE,
            "copy_budget": info.budget,
            "seed": config.SEED,
            "families": families_document(condition),
            "tuning_metric": "val_macro_f1",
            "probability": config.PROBABILITY,
            "random_state": config.RANDOM_STATE,
            "materiality_threshold": config.MATERIALITY_THRESHOLD,
            "materiality_source": config.MATERIALITY_DECISION,
        },
        "changed_factor": condition.changed_factor,
        "control_id": config.CONTROL_ID,
        "command": command,
        "environment": environment,
        "counts": {
            **binding["counts"],
            "train_real_by_class": binding["train_by_class"],
            "val_by_class": binding["val_by_class"],
            "test_rows_counted": binding["test_rows_counted"],
            "test_rows_loaded": binding["test_rows_loaded"],
        },
        "copy_plan_summary": count_summary(bundle, condition, info),
        "validation_metrics": evaluation["val"]["metrics"],
        "train_metrics": evaluation["train"]["metrics"],
        "confusion_matrix_val": evaluation["val"]["confusion_matrix"],
        "confusion_labels": list(TRAINABLE_SPECIES),
        "train_val_gap_macro_f1": evaluation["train_val_gap_macro_f1"],
        "checks": condition_checks,
        "test_access": dict(config.TEST_ACCESS),
        "model_path": artifact_paths["model"],
        "runtime": {
            "fit_seconds": evaluation["fit_seconds"],
            "elapsed_seconds": timestamps["elapsed_seconds"],
        },
        "artifacts": artifact_paths,
        "manifest_binding": {
            "path": binding["manifest_path"],
            "sha256": binding["manifest"]["manifest_sha256"],
            "split_fingerprint": binding["manifest"]["split_fingerprint"],
            "order_replay": binding["order_replay"],
            "decisions_cited": ["D-012", "D-013"],
        },
        "known_limitations": [
            "Validation-only selection; test split locked (D-012/D-013).",
            "Local dataset root; not Drive-full (D-004).",
            "Thalassia hemprichii held out; eight-class result (D-001).",
            "Near-duplicate cross-split risk remains; D-003 open.",
            "Materiality threshold is OPEN (D-008, provisional +0.005).",
            "halophila_minor validation support is small (3), so its F1 is unstable.",
        ],
        "status": "COMPLETE (pending review)",
        "recommended_next_action": "Orchestrator review; test scoring deferred to Phase 6.",
    }

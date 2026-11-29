"""Builders for Phase 1 run metadata: provenance, run record and summary.

All timestamps are UTC. `recorded_at` is the FINISH timestamp, matching the
baseline record semantics; `run_id` is generated at start when needed.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from ml.experiments.seagrass_ml.baseline.context import parse_stamp

V1_VAL_MACRO_F1 = 0.468
SHAPE_GATE = 0.55
STUDY_TEST_ACCURACY = 0.85
MAX_PER_CLASS = 400
TEST_ACCESS_DECISION = "D-010"
CONTROL_ID = "BASE-20261106"
TEST_NOTE = "authorized baseline reproduction (D-010); not used for tuning"


def build_counts(
    *,
    listed: int,
    kept: int,
    skipped: int,
    duplicates_dropped: int,
    after_cap: int,
    real_train_counts: dict[str, int],
    train_class_counts: dict[str, int],
    n_val: int,
    n_test: int,
) -> dict[str, Any]:
    """Single source of counts; guards the historical len(dict) == 8 bug."""
    n_train_real = sum(real_train_counts.values())
    n_train_augmented = sum(train_class_counts.values())
    assert n_train_real == 1142, f"unexpected n_train_real {n_train_real}"
    assert n_train_real == sum(real_train_counts.values()), "n_train_real assertion failed"
    assert n_train_augmented == sum(train_class_counts.values()), "n_train_augmented assertion failed"
    return {
        "listed": listed,
        "kept": kept,
        "skipped": skipped,
        "duplicates_dropped": duplicates_dropped,
        "after_cap": after_cap,
        "n_train_real": n_train_real,
        "n_train_augmented": n_train_augmented,
        "n_val": n_val,
        "n_test": n_test,
        "train_real_counts": dict(sorted(real_train_counts.items())),
        "train_class_counts": dict(sorted(train_class_counts.items())),
    }


def artifact_paths(out_dir: Path) -> dict[str, str]:
    return {
        "model": str(out_dir / "svm_seagrass_phase01.joblib"),
        "label_map": str(out_dir / "label_map.json"),
        "feature_spec": str(out_dir / "feature_spec.json"),
        "metrics": str(out_dir / "metrics.json"),
        "manifest": str(out_dir / "split_manifest.json"),
    }


def build_provenance(
    *,
    git: dict[str, str],
    data_root: Path,
    manifest: dict[str, Any],
    version: str,
    env: dict[str, str],
    counts: dict[str, Any],
    metrics: dict[str, Any],
    out_dir: Path,
    started_at: str,
    finished_at: str,
    run_id: str,
    shared_files_unchanged: bool,
) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "commit": git["commit"],
        "branch": git["branch"],
        "phase": "phase-01-baseline",
        "data_root": str(data_root),
        "manifest_sha256": manifest["manifest_sha256"],
        "split_fingerprint": manifest["split_fingerprint"],
        "seed": metrics["split_seed"],
        "feature_version": version,
        "test_access_decision": TEST_ACCESS_DECISION,
        "started_at": started_at,
        "finished_at": finished_at,
        "recorded_at": finished_at,
        "run_id": run_id,
        "config": {
            "max_per_class": metrics["max_per_class"],
            "variant": metrics["variant"],
            "image_size": metrics["image_size"],
            "augment": metrics["augment"],
            "selection": metrics["selection"],
        },
        "counts": counts,
        "environment": env,
        "shared_files_unchanged": shared_files_unchanged,
        "artifact_paths": artifact_paths(out_dir),
        "notes": [
            "Candidate artifact written to phase-01 directory only; baseline artifacts untouched.",
            "No global append to ml/artifacts/run_log.* performed by this runner.",
            "Test metrics are authorized baseline reproduction evidence only (D-010).",
        ],
    }


def build_run_record(
    *,
    git: dict[str, str],
    data_root: Path,
    manifest: dict[str, Any],
    version: str,
    env: dict[str, str],
    counts: dict[str, Any],
    metrics: dict[str, Any],
    out_dir: Path,
    started_at: str,
    finished_at: str,
    run_id: str,
    elapsed_seconds: float,
    fit_seconds: float,
) -> dict[str, Any]:
    real = counts["train_real_counts"]
    augmented = counts["train_class_counts"]
    return {
        "schema_version": "1.0",
        "experiment_id": "PHASE01-BASE-20261106-REPRO",
        "phase": "phase-01-baseline",
        "owner": "Agent 1",
        "date": parse_stamp(finished_at).strftime("%Y-%m-%d"),
        "recorded_at": finished_at,
        "started_at": started_at,
        "finished_at": finished_at,
        "run_id": run_id,
        "commit": git["commit"],
        "data_root": str(data_root),
        "manifest_sha256": manifest["manifest_sha256"],
        "split_fingerprint": manifest["split_fingerprint"],
        "seed": metrics["split_seed"],
        "feature_version": version,
        "test_access_decision": TEST_ACCESS_DECISION,
        "config": {
            "best_params": metrics["best_params"],
            "max_per_class": metrics["max_per_class"],
            "variant": metrics["variant"],
            "image_size": metrics["image_size"],
            "augment": metrics["augment"],
            "tuning_metric": "val_macro_f1",
        },
        "changed_factor": "none (baseline reproduction)",
        "control_id": CONTROL_ID,
        "command": " ".join([
            sys.executable, "-m", "ml.experiments.seagrass_ml.baseline.run_baseline"
        ]),
        "environment": env,
        "counts": counts,
        "real_vs_augmented_train_counts": {
            "real": counts["n_train_real"],
            "augmented_total_train": counts["n_train_augmented"],
            "real_by_class": real,
            "augmented_by_class": augmented,
        },
        "validation_metrics": {
            "accuracy": metrics["val_accuracy"],
            "macro_f1": metrics["val_report"]["macro avg"]["f1-score"],
            "accepted_accuracy": metrics["val_accepted_accuracy"],
            "accepted_coverage": metrics["val_accepted_coverage"],
        },
        "test_metrics": {
            "accuracy": metrics["test_accuracy"],
            "macro_f1": metrics["test_report"]["macro avg"]["f1-score"],
            "accepted_accuracy": metrics["test_accepted_accuracy"],
            "accepted_coverage": metrics["test_accepted_coverage"],
            "authorization": TEST_ACCESS_DECISION,
            "note": TEST_NOTE,
        },
        "threshold": {
            "value": metrics["retake_threshold"],
            "rule": metrics["retake_rule"],
            "study_line_met": metrics["retake_study_line_met"],
        },
        "coverage": {
            "val": metrics["val_accepted_coverage"],
            "test": metrics["test_accepted_coverage"],
        },
        "runtime": {"elapsed_seconds": elapsed_seconds, "fit_seconds": fit_seconds},
        "artifacts": artifact_paths(out_dir),
        "known_limitations": [
            "Local dataset root; not Drive-full dataset (D-004).",
            "Near-duplicate cross-split risk audited separately; split not changed (D-003).",
            "Thalassia hemprichii held out; eight-class result (D-001).",
            "Scores may vary across library/hardware; compare to baseline with documented tolerance.",
        ],
        "acceptance_status": "PENDING_REVIEW",
        "recommended_next_action": "Orchestrator review of Phase 1 evidence; test evidence only under D-010.",
    }


def build_summary(
    *,
    run_id: str,
    manifest: dict[str, Any],
    version: str,
    metrics: dict[str, Any],
    counts: dict[str, Any],
    schema_check: dict[str, Any],
    shared_files_unchanged: bool,
    git: dict[str, str],
    started_at: str,
    finished_at: str,
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "manifest_sha256": manifest["manifest_sha256"],
        "split_fingerprint": manifest["split_fingerprint"],
        "feature_version": version,
        "best_params": metrics["best_params"],
        "started_at": started_at,
        "finished_at": finished_at,
        "recorded_at": finished_at,
        "val_accuracy": metrics["val_accuracy"],
        "val_macro_f1": metrics["val_report"]["macro avg"]["f1-score"],
        "test_accuracy": metrics["test_accuracy"],
        "test_macro_f1": metrics["test_report"]["macro avg"]["f1-score"],
        "test_access_decision": TEST_ACCESS_DECISION,
        "test_label": "authorized baseline reproduction",
        "threshold": metrics["retake_threshold"],
        "val_accepted_accuracy": metrics["val_accepted_accuracy"],
        "val_accepted_coverage": metrics["val_accepted_coverage"],
        "test_accepted_accuracy": metrics["test_accepted_accuracy"],
        "test_accepted_coverage": metrics["test_accepted_coverage"],
        "counts": {
            "listed": counts["listed"],
            "kept": counts["kept"],
            "skipped": counts["skipped"],
            "after_cap": counts["after_cap"],
            "train_real": counts["n_train_real"],
            "train_augmented": counts["n_train_augmented"],
            "val": counts["n_val"],
            "test": counts["n_test"],
        },
        "schema_validation": schema_check,
        "shared_files_unchanged": shared_files_unchanged,
        "git": git,
    }


def macro_f1(report: dict[str, Any]) -> float:
    return float(report["macro avg"]["f1-score"])

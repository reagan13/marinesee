"""Documented Phase 1 metadata repair — no retraining, no re-scoring.

Why: the audited Phase 1 artifacts have correct model/split/features/metrics,
but three metadata defects (n_train_real=8, recorded_at before started_at, and
an undeclared test authorization). Re-running training would score the frozen
test split a second time, which D-010 does not authorize. This script therefore
rebuilds ONLY metadata from the existing metrics.json + split_manifest.json
using the same builders as run_baseline.py, then proves the model bytes and all
metric values are unchanged.

Usage:
    python -m ml.experiments.seagrass_ml.baseline.repair_metadata \
        --out-dir ml/artifacts/candidates/phase-01
"""

from __future__ import annotations

import argparse
import copy
import sys
from datetime import datetime, timezone
from pathlib import Path

from ml.experiments.seagrass_ml.baseline.comparison import write_comparison
from ml.experiments.seagrass_ml.baseline.context import env_versions, finish_from_start, git_info
from ml.experiments.seagrass_ml.baseline.record import (
    TEST_ACCESS_DECISION,
    build_counts,
    build_provenance,
    build_run_record,
    build_summary,
)
from ml.experiments.seagrass_ml.common.consistency import counts_consistency
from ml.experiments.seagrass_ml.common.hashing import (
    canonical_json_sha256,
    read_json,
    sha256_file,
    write_json,
)
from ml.experiments.seagrass_ml.common.schemas import validate, validate_all

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

AUDITED_RECORDED_AT = "2026-11-18T14:37:42Z"

METRIC_KEYS = (
    "val_accuracy", "test_accuracy", "retake_threshold", "best_params",
    "val_accepted_accuracy", "val_accepted_coverage",
    "test_accepted_accuracy", "test_accepted_coverage",
)


def metric_fingerprint(metrics: dict) -> str:
    """Hash the frozen scores/params only; timestamp fields are metadata."""
    payload = {
        key: metrics.get(key) for key in METRIC_KEYS
    }
    payload["macro_f1"] = metrics["val_report"]["macro avg"]["f1-score"]
    payload["test_macro_f1"] = metrics["test_report"]["macro avg"]["f1-score"]
    payload["counts"] = {
        "listed": metrics["listed"], "kept": metrics["kept"], "skipped": metrics["skipped"],
        "n_train": metrics["n_train"], "n_val": metrics["n_val"], "n_test": metrics["n_test"],
        "train_real_counts": metrics["train_real_counts"],
        "train_class_counts": metrics["train_class_counts"],
    }
    return canonical_json_sha256(payload)


def add_split_fingerprint(manifest: dict) -> dict:
    """Add portable fingerprint without changing manifest_sha256 or files."""
    original_hash = manifest["manifest_sha256"]
    portable = {
        key: manifest[key]
        for key in (
            "schema_version", "variant", "species", "max_per_class",
            "seed", "counts", "files",
        )
    }
    fingerprint = canonical_json_sha256(portable)
    updated = copy.deepcopy(manifest)
    updated["split_fingerprint"] = fingerprint
    assert updated["manifest_sha256"] == original_hash, "manifest_sha256 changed"
    assert updated["files"] == manifest["files"], "manifest files changed"
    assert updated["counts"] == manifest["counts"], "manifest counts changed"
    return updated


def schema_negative_test(run_record: dict, manifest: dict) -> dict:
    """Mutate n_train_real to 8 and prove the hardened check rejects it."""
    bad = copy.deepcopy(run_record)
    real_sum = sum(bad["counts"]["train_real_counts"].values())
    bad["counts"]["n_train_real"] = 8
    ok, errors = validate(bad, "run_record.schema.json")
    semantic = counts_consistency(bad["counts"], manifest["counts"])
    failed = (not ok) or (not semantic["pass"])
    return {
        "kind": "schema_negative_test",
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mutation": {"field": "counts.n_train_real", "from": real_sum, "to": 8},
        "schema_valid": ok,
        "schema_errors": errors,
        "semantic_valid": semantic["pass"],
        "semantic_checks": semantic["checks"],
        "semantic_errors": [
            name for name, passed in semantic["checks"].items() if not passed
        ],
        "combined_valid": ok and semantic["pass"],
        "failed_as_expected": failed,
        "note": "8 is a valid integer, so the cross-field semantic check is required to catch the bug.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Repair Phase 1 metadata without retraining.")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    out_dir = args.out_dir.resolve()
    if out_dir.parent.name != "candidates":
        raise SystemExit("refusing to write outside ml/artifacts/candidates/*")

    metrics = read_json(out_dir / "metrics.json")
    old_run = read_json(out_dir / "run_record.json")
    old_prov = read_json(out_dir / "provenance.json")
    old_summary = read_json(out_dir / "reproduction_summary.json")
    manifest = read_json(out_dir / "split_manifest.json")

    model_hash_before = sha256_file(out_dir / "svm_seagrass_phase01.joblib")
    metric_hash_before = metric_fingerprint(metrics)
    model_path_before = metrics.get("model_path", str(out_dir / "svm_seagrass_phase01.joblib"))

    counts = build_counts(
        listed=metrics["listed"], kept=metrics["kept"], skipped=metrics["skipped"],
        duplicates_dropped=metrics["duplicates_dropped"], after_cap=metrics["images_this_run"],
        real_train_counts=metrics["train_real_counts"],
        train_class_counts=metrics["train_class_counts"],
        n_val=metrics["n_val"], n_test=metrics["n_test"],
    )
    assert counts["n_train_real"] == 1142 and counts["n_train_augmented"] == 1667

    started_at = metrics["started_at"]
    elapsed_seconds = float(metrics["elapsed_seconds"])
    finished_at = finish_from_start(started_at, elapsed_seconds)
    assert finished_at >= started_at, "recorded_at must not precede started_at"
    run_id = old_summary["run_id"]

    env = env_versions()
    assert env == old_prov["environment"], "environment drift; stop and report"
    git = git_info(ROOT)
    assert git["commit"] == old_prov["commit"], "git commit drift; stop and report"
    git["status_short"] = old_summary["git"]["status_short"]

    manifest = add_split_fingerprint(manifest)
    write_json(out_dir / "split_manifest.json", manifest)

    provenance = build_provenance(
        git=git, data_root=Path(metrics["data_root"]), manifest=manifest,
        version=metrics["feature_version"], env=env, counts=counts, metrics=metrics,
        out_dir=out_dir, started_at=started_at, finished_at=finished_at,
        run_id=run_id, shared_files_unchanged=old_prov["shared_files_unchanged"],
    )
    run_record = build_run_record(
        git=git, data_root=Path(metrics["data_root"]), manifest=manifest,
        version=metrics["feature_version"], env=env, counts=counts, metrics=metrics,
        out_dir=out_dir, started_at=started_at, finished_at=finished_at, run_id=run_id,
        elapsed_seconds=elapsed_seconds, fit_seconds=float(metrics["fit_seconds"]),
    )
    updated_metrics = copy.deepcopy(metrics)
    updated_metrics["recorded_at"] = finished_at
    updated_metrics["finished_at"] = finished_at
    schema_check = validate_all(run_record, updated_metrics, provenance)

    write_json(out_dir / "metrics.json", updated_metrics)
    write_json(out_dir / "provenance.json", provenance)
    write_json(out_dir / "run_record.json", run_record)
    write_json(out_dir / "schema_validation.json", schema_check)

    summary = build_summary(
        run_id=run_id, manifest=manifest, version=metrics["feature_version"],
        metrics=metrics, counts=counts, schema_check=schema_check,
        shared_files_unchanged=old_prov["shared_files_unchanged"], git=git,
        started_at=started_at, finished_at=finished_at,
    )
    write_json(out_dir / "reproduction_summary.json", summary)

    model_hash_after = sha256_file(out_dir / "svm_seagrass_phase01.joblib")
    metric_hash_after = metric_fingerprint(read_json(out_dir / "metrics.json"))
    assert model_hash_before == model_hash_after, "model changed; stop"
    assert metric_hash_before == metric_hash_after, "metrics changed; stop"

    negative = schema_negative_test(run_record, manifest)
    write_json(out_dir / "schema_negative_test.json", negative)
    comparison = write_comparison(out_dir)

    repair = {
        "kind": "metadata_repair",
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "script": "ml/experiments/seagrass_ml/baseline/repair_metadata.py",
        "rationale": "D-010 authorizes one test access; metadata-only repair avoids a second test scoring.",
        "fixes": {
            "counts.n_train_real": {"from": len(metrics["train_real_counts"]), "to": counts["n_train_real"]},
            "recorded_at": {"from": AUDITED_RECORDED_AT, "to": finished_at},
            "started_at": started_at,
            "finished_at": finished_at,
            "test_metrics.authorization": {"from": old_run["test_metrics"].get("authorized"), "to": TEST_ACCESS_DECISION},
            "split_fingerprint": manifest["split_fingerprint"],
        },
        "proof_unchanged": {
            "model_path": model_path_before,
            "model_sha256_before": model_hash_before,
            "model_sha256_after": model_hash_after,
            "metric_fingerprint_before": metric_hash_before,
            "metric_fingerprint_after": metric_hash_after,
            "manifest_sha256": manifest["manifest_sha256"],
        },
        "schema_validation": schema_check,
        "schema_negative_test_failed_as_expected": negative["failed_as_expected"],
        "baseline_comparison_all_pass": comparison["all_pass"],
    }
    write_json(out_dir / "metadata_repair.json", repair)
    print(
        f"repaired n_train_real={counts['n_train_real']} recorded_at={finished_at} "
        f"model_unchanged={model_hash_before == model_hash_after} "
        f"metrics_unchanged={metric_hash_before == metric_hash_after} "
        f"comparison_pass={comparison['all_pass']}"
    )


if __name__ == "__main__":
    main()

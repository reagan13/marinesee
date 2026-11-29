"""Phase 5 checks: frozen control, determinism, schemas, test lock, shared files."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from . import config, modeling, records, validate
from .data import Bundle

FORBIDDEN_KEYS = {
    "test_metrics",
    "test_accuracy",
    "test_report",
    "test_predictions",
    "confusion_matrix_test",
    "test_proba",
    "test_confusion_matrix",
}
TOLERANCE = 1e-12


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _find_forbidden(value: Any, path: str = "$") -> list[str]:
    hits: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            next_path = f"{path}.{key}"
            if key in FORBIDDEN_KEYS:
                hits.append(next_path)
            hits.extend(_find_forbidden(child, next_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            hits.extend(_find_forbidden(child, f"{path}[{index}]"))
    return hits


def control_reproduction(rows: list[dict[str, Any]]) -> dict[str, Any]:
    matches = [row for row in rows if row["candidate_id"] == config.CONTROL_ID]
    if len(matches) != 1:
        return {"passed": False, "error": f"expected one control row, found {len(matches)}"}
    row = matches[0]
    acc_match = abs(row["val_accuracy"] - config.CONTROL_VAL_ACCURACY) <= TOLERANCE
    f1_match = abs(row["val_macro_f1"] - config.CONTROL_VAL_MACRO_F1) <= TOLERANCE
    return {
        "control_id": config.CONTROL_ID,
        "expected": {
            "val_accuracy": config.CONTROL_VAL_ACCURACY,
            "val_macro_f1": config.CONTROL_VAL_MACRO_F1,
        },
        "observed": {
            "val_accuracy": row["val_accuracy"],
            "val_macro_f1": row["val_macro_f1"],
        },
        "accuracy_match": bool(acc_match),
        "macro_f1_match": bool(f1_match),
        "passed": bool(acc_match and f1_match),
    }


def determinism_check(bundle: Bundle, control_row: dict[str, Any]) -> dict[str, Any]:
    item = config.candidate(config.CONTROL_ID)
    result = modeling.fit_candidate(item, bundle.x_train, bundle.y_train, bundle.x_val, bundle.y_val)
    digest = result["val_predictions_digest"]
    return {
        "candidate_id": config.CONTROL_ID,
        "first_digest": control_row["val_predictions_digest"],
        "second_digest": digest,
        "passed": bool(digest == control_row["val_predictions_digest"]),
    }


def test_lock(bundle: Bundle, out_dir: Path) -> dict[str, Any]:
    cache_keys = bundle.provenance.get("phase4_cache_keys", [])
    cache_hits = [key for key in cache_keys if "test" in str(key).lower()]
    scanned: list[str] = []
    forbidden: dict[str, list[str]] = {}
    access_bad: list[str] = []
    extra = [
        out_dir / "search_results.json",
        out_dir / "comparison.json",
        out_dir / "winner" / "metrics.json",
        out_dir / "winner" / "run_record.json",
    ]
    paths = sorted(out_dir.glob("conditions/*/*.json")) + [path for path in extra if path.is_file()]
    for path in paths:
        document = _read_json(path)
        scanned.append(str(path))
        hits = _find_forbidden(document)
        if hits:
            forbidden[str(path)] = hits
        if "test_access" in document and document["test_access"].get("accessed") is not False:
            access_bad.append(str(path))
        counts = document.get("counts", {})
        if "test_rows_loaded" in counts and counts["test_rows_loaded"] != 0:
            access_bad.append(str(path))
    return {
        "cache_test_keys": cache_hits,
        "cache_clean": not cache_hits,
        "documents_scanned": len(scanned),
        "forbidden_keys": forbidden,
        "access_violations": access_bad,
        "test_rows_counted": bundle.counts["test_counted"],
        "test_rows_loaded": 0,
        "passed": not cache_hits and not forbidden and not access_bad,
    }


def schema_checks(out_dir: Path) -> dict[str, Any]:
    records_to_check = sorted(out_dir.glob("conditions/*/run_record.json"))
    metrics_to_check = sorted(out_dir.glob("conditions/*/metrics.json"))
    winner_record = out_dir / "winner" / "run_record.json"
    winner_metrics = out_dir / "winner" / "metrics.json"
    if winner_record.is_file():
        records_to_check.append(winner_record)
    if winner_metrics.is_file():
        metrics_to_check.append(winner_metrics)
    run_errors: dict[str, list[str]] = {}
    metric_errors: dict[str, list[str]] = {}
    for path in records_to_check:
        result = validate.validate_file(path, "run_record")
        if not result["valid"]:
            run_errors[str(path)] = result["errors"]
    for path in metrics_to_check:
        result = validate.validate_file(path, "metrics")
        if not result["valid"]:
            metric_errors[str(path)] = result["errors"]
    return {
        "run_records_checked": len(records_to_check),
        "metrics_checked": len(metrics_to_check),
        "run_record_errors": run_errors,
        "metrics_errors": metric_errors,
        "passed": bool(records_to_check) and bool(metrics_to_check) and not run_errors and not metric_errors,
    }


def negative_schema_test(out_dir: Path) -> dict[str, Any]:
    path = out_dir / "conditions" / config.CONTROL_ID / "run_record.json"
    document = _read_json(path)
    document["test_accuracy"] = 0.99
    result = validate.validate_document(document, "run_record")
    return {"rejected": not result["valid"], "errors": result["errors"][:3]}


def shared_files() -> dict[str, Any]:
    diff = subprocess.run(
        ["git", "diff", "--name-only", "--", "ml/src"],
        capture_output=True,
        text=True,
        check=False,
    )
    status = subprocess.run(
        ["git", "status", "--short", "--", "ml/src"],
        capture_output=True,
        text=True,
        check=False,
    )
    changed = [line for line in diff.stdout.splitlines() if line.strip()]
    dirty = [line for line in status.stdout.splitlines() if line.strip()]
    return {
        "changed_files": changed,
        "status_entries": dirty,
        "passed": not changed and not dirty and diff.returncode == 0 and status.returncode == 0,
    }


def winner_check(out_dir: Path) -> dict[str, Any]:
    winner_dir = out_dir / "winner"
    model_path = winner_dir / "model.joblib"
    threshold_path = winner_dir / "threshold.json"
    if not model_path.is_file() or not threshold_path.is_file():
        return {"passed": False, "error": "winner artifact is missing"}
    model = joblib.load(model_path)
    threshold = _read_json(threshold_path)
    has_proba = hasattr(model, "predict_proba")
    value = float(threshold.get("retake_threshold", -1))
    return {
        "model_path": str(model_path),
        "has_predict_proba": bool(has_proba),
        "retake_threshold": value,
        "threshold_in_unit_interval": bool(0.0 <= value <= 1.0),
        "threshold_fit_scope": threshold.get("fit_scope"),
        "passed": bool(has_proba and 0.0 <= value <= 1.0 and threshold.get("fit_scope") == "validation only"),
    }


def build_checks(
    bundle: Bundle,
    rows: list[dict[str, Any]],
    out_dir: Path,
    environment: dict[str, str],
) -> dict[str, Any]:
    control = control_reproduction(rows)
    determinism = determinism_check(bundle, next(row for row in rows if row["candidate_id"] == config.CONTROL_ID))
    schemas = schema_checks(out_dir)
    negative = negative_schema_test(out_dir)
    lock = test_lock(bundle, out_dir)
    shared = shared_files()
    winner = winner_check(out_dir)
    checks = {
        "manifest_hash_match": bundle.manifest_sha256 == config.EXPECTED_MANIFEST_SHA256,
        "split_fingerprint_match": bundle.split_fingerprint == config.EXPECTED_SPLIT_FINGERPRINT,
        "train_count_match": bundle.counts["train_total"] == config.EXPECTED_COUNTS["train_augmented"],
        "val_count_match": bundle.counts["val"] == config.EXPECTED_COUNTS["val"],
        "test_count_match": bundle.counts["test_counted"] == config.EXPECTED_COUNTS["test"],
        "candidate_count_match": len(rows) == len(config.CANDIDATES),
        "control_reproduction": control["passed"],
        "determinism": determinism["passed"],
        "schemas_valid": schemas["passed"],
        "negative_schema_test": negative["rejected"],
        "test_lock": lock["passed"],
        "shared_files_unchanged": shared["passed"],
        "winner_artifact": winner["passed"],
        "test_rows_loaded_zero": bundle.counts["test_loaded"] == 0,
    }
    failed = [name for name, passed in checks.items() if not passed]
    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "environment": environment,
        "checks": checks,
        "failed": failed,
        "all_pass": not failed,
        "control_reproduction": control,
        "determinism": determinism,
        "schemas": schemas,
        "negative_schema_test": negative,
        "test_lock": lock,
        "shared_files": shared,
        "winner": winner,
        "counts": records.counts_document(bundle),
    }

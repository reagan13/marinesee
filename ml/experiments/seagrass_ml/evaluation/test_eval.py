"""One-shot official Phase 6 test evaluation on the frozen configuration."""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from ml.src.features import extract_vector
from ml.src.identify import acceptance
from ml.src.preprocess import load_prepared

from . import config
from .data import read_json, sha256_file
from .freeze import canonical_hash, git_commit


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _load_frozen(out_dir: Path) -> dict[str, Any]:
    frozen = read_json(out_dir / "frozen_config.json")
    payload = {key: value for key, value in frozen.items() if key != "freeze_sha256"}
    if canonical_hash(payload) != frozen.get("freeze_sha256"):
        raise RuntimeError("frozen_config.json hash is invalid")
    model_path = Path(frozen["artifacts"]["model"]["frozen_path"])
    if sha256_file(model_path) != frozen["artifacts"]["model"]["sha256"]:
        raise RuntimeError("frozen model hash is invalid")
    if frozen["official_test"].get("runs_completed") != 0:
        raise RuntimeError("official test was already completed in frozen_config")
    return frozen


def _test_rows(manifest_path: Path, data_root: Path, verify_files: bool) -> list[dict[str, Any]]:
    manifest = read_json(manifest_path)
    if manifest.get("manifest_sha256") != config.EXPECTED_MANIFEST_SHA256:
        raise RuntimeError("manifest hash mismatch")
    if manifest.get("split_fingerprint") != config.EXPECTED_SPLIT_FINGERPRINT:
        raise RuntimeError("split fingerprint mismatch")
    rows = [
        row
        for row in manifest.get("files", [])
        if row.get("decision") == "selected" and row.get("split") == "test"
    ]
    if len(rows) != config.EXPECTED_COUNTS["test"]:
        raise RuntimeError(f"test row count {len(rows)} != {config.EXPECTED_COUNTS['test']}")
    if verify_files:
        for row in rows:
            path = (data_root / row["rel_path"]).resolve()
            if not path.is_file():
                raise FileNotFoundError(path)
            if sha256_file(path) != row.get("file_sha256"):
                raise RuntimeError(f"test file hash mismatch: {row['rel_path']}")
    return rows


def verify_feature_parity(data_root: Path, cache_path: Path) -> dict[str, Any]:
    cache = np.load(cache_path, allow_pickle=False)
    paths = [str(value) for value in cache["val_rel_paths"]]
    labels = [str(value) for value in cache["val_labels"]]
    expected = np.asarray(cache["x_v3_val"], dtype=np.float64)
    if len(paths) != len(expected):
        raise RuntimeError("validation cache path/feature count mismatch")
    diffs: list[float] = []
    mismatches: list[str] = []
    started = time.perf_counter()
    for index, rel_path in enumerate(paths):
        rgb = load_prepared((data_root / rel_path).resolve(), size=config.IMAGE_SIZE)
        vector = np.asarray(extract_vector(rgb, version="v3"), dtype=np.float64)
        delta = float(np.max(np.abs(vector - expected[index])))
        diffs.append(delta)
        if delta > 1e-12:
            mismatches.append(rel_path)
    return {
        "checked": len(paths),
        "labels_checked": len(set(labels)),
        "max_abs_diff": max(diffs) if diffs else None,
        "mismatches": mismatches,
        "pass": not mismatches,
        "seconds": time.perf_counter() - started,
        "scope": "validation rows only; test rows not opened",
    }


def extract_test_features(rows: list[dict[str, Any]], data_root: Path) -> tuple[np.ndarray, list[dict[str, Any]]]:
    vectors: list[np.ndarray] = []
    provenance: list[dict[str, Any]] = []
    started = time.perf_counter()
    for index, row in enumerate(rows):
        path = (data_root / row["rel_path"]).resolve()
        rgb = load_prepared(path, size=config.IMAGE_SIZE)
        if tuple(rgb.shape) != (config.IMAGE_SIZE, config.IMAGE_SIZE, 3):
            raise RuntimeError(f"unexpected prepared shape for {row['rel_path']}: {rgb.shape}")
        vector = np.asarray(extract_vector(rgb, version="v3"), dtype=np.float64)
        if vector.shape != (config.FEATURE_LENGTH,):
            raise RuntimeError(f"unexpected feature length for {row['rel_path']}: {vector.shape}")
        vectors.append(vector)
        provenance.append({"rel_path": row["rel_path"], "label": row["label_slug"]})
        if (index + 1) % 50 == 0:
            print(f"featurized {index + 1}/{len(rows)} test images", flush=True)
    x_test = np.vstack(vectors)
    return x_test, provenance


def _confusion(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, Any]:
    from sklearn.metrics import confusion_matrix

    matrix = confusion_matrix(y_true, y_pred, labels=list(config.EXPECTED_LABELS))
    return {"labels": list(config.EXPECTED_LABELS), "matrix": matrix.astype(int).tolist()}


def score_frozen(
    frozen: dict[str, Any],
    rows: list[dict[str, Any]],
    x_test: np.ndarray,
) -> dict[str, Any]:
    from ml.experiments.seagrass_ml.svm.metrics import metric_document

    model = joblib.load(frozen["artifacts"]["model"]["frozen_path"])
    threshold = float(frozen["selected_config"]["retake_threshold"])
    y_true = np.asarray([row["label_slug"] for row in rows], dtype=str)
    started = time.perf_counter()
    y_pred = np.asarray(model.predict(x_test), dtype=str)
    inference_seconds = time.perf_counter() - started
    probabilities = np.asarray(model.predict_proba(x_test), dtype=float)
    confidence = probabilities.max(axis=1)
    correct = y_true == y_pred
    raw = metric_document(y_true, y_pred)
    accepted = acceptance(confidence, correct, threshold)
    accepted_errors = int((~correct & (confidence >= threshold)).sum())
    raw_accuracy_met = raw["accuracy"] >= 0.85
    accepted_accuracy_met = accepted["accuracy"] is not None and accepted["accuracy"] >= 0.85
    accepted_coverage_met = accepted["coverage"] >= 0.30
    return {
        "raw": raw,
        "confusion": _confusion(y_true, y_pred),
        "accepted": {
            "threshold": threshold,
            "accepted": accepted["accepted"],
            "coverage": accepted["coverage"],
            "accuracy": accepted["accuracy"],
            "errors": accepted_errors,
        },
        "study_line": {
            "target": 0.85,
            "raw_accuracy_met": raw_accuracy_met,
            "accepted_accuracy_met": accepted_accuracy_met,
            "accepted_coverage_met": accepted_coverage_met,
            "accepted_study_line_met": accepted_accuracy_met and accepted_coverage_met,
        },
        "predictions": [
            {
                "rel_path": row["rel_path"],
                "true": str(y_true[index]),
                "predicted": str(y_pred[index]),
                "confidence": float(confidence[index]),
                "correct": bool(correct[index]),
                "accepted": bool(confidence[index] >= threshold),
            }
            for index, row in enumerate(rows)
        ],
        "runtime": {
            "feature_seconds": None,
            "inference_seconds": inference_seconds,
            "rows": len(rows),
        },
    }


def run_official(out_dir: Path) -> dict[str, Any]:
    official_dir = out_dir / "official_test"
    if (official_dir / "official_metrics.json").exists() or (official_dir / "test_access.json").exists():
        raise RuntimeError("official test evidence already exists; refusing a second run")
    frozen = _load_frozen(out_dir)
    data_root = Path(read_json(config.DEFAULT_MANIFEST)["data_root"])
    parity = verify_feature_parity(data_root, config.PHASE4_CACHE)
    if not parity["pass"]:
        raise RuntimeError("validation feature parity failed; refusing test access")
    rows = _test_rows(config.DEFAULT_MANIFEST, data_root, verify_files=True)
    started = time.perf_counter()
    x_test, provenance = extract_test_features(rows, data_root)
    feature_seconds = time.perf_counter() - started
    scored = score_frozen(frozen, rows, x_test)
    scored["runtime"]["feature_seconds"] = feature_seconds
    accessed_at = _utc_now()
    access = {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "accessed": True,
        "decision": "D-018 (official test access)",
        "accessed_at": accessed_at,
        "operator": "Agent 6 (authorized by human project owner via D-018)",
        "freeze_sha256": frozen["freeze_sha256"],
        "model_sha256": frozen["artifacts"]["model"]["sha256"],
        "commit": git_commit(),
        "test_rows_in_manifest": len(rows),
        "test_rows_loaded": len(rows),
        "test_images_opened": len(rows),
        "test_scored": True,
        "runs_completed": 1,
        "feature_pipeline": "ml.src.preprocess.load_prepared -> ml.src.features.extract_vector(v3)",
        "feature_parity": parity,
        "x_test_sha256": hashlib.sha256(np.ascontiguousarray(x_test).tobytes()).hexdigest(),
        "prohibited_after_access": [
            "model change",
            "feature change",
            "threshold change",
            "split or label change",
            "second test run",
            "post-test tuning",
        ],
    }
    metrics = {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "status": "COMPLETE (official test scored once; pending orchestrator review)",
        "freeze_sha256": frozen["freeze_sha256"],
        "model_sha256": frozen["artifacts"]["model"]["sha256"],
        "threshold": frozen["selected_config"]["retake_threshold"],
        "counts": {"test": len(rows), "loaded": len(rows), "scored": len(rows)},
        "raw": scored["raw"],
        "accepted": scored["accepted"],
        "study_line": scored["study_line"],
        "confusion": scored["confusion"],
        "runtime": scored["runtime"],
        "feature_parity": parity,
        "test_access": access,
    }
    official_dir.mkdir(parents=True, exist_ok=True)
    _write(official_dir / "test_access.json", access)
    _write(official_dir / "official_metrics.json", metrics)
    _write(official_dir / "test_predictions.json", {"predictions": scored["predictions"]})
    _write(official_dir / "test_confusion_matrix.json", scored["confusion"])
    _write(official_dir / "feature_parity.json", parity)
    checks = {
        "all_pass": (
            parity["pass"]
            and len(rows) == config.EXPECTED_COUNTS["test"]
            and metrics["counts"]["loaded"] == config.EXPECTED_COUNTS["test"]
            and access["runs_completed"] == 1
            and access["freeze_sha256"] == frozen["freeze_sha256"]
        ),
        "test_rows": len(rows),
        "runs_completed": access["runs_completed"],
        "feature_parity": parity["pass"],
        "freeze_hash_match": access["freeze_sha256"] == frozen["freeze_sha256"],
        "model_hash_match": access["model_sha256"] == frozen["artifacts"]["model"]["sha256"],
    }
    _write(official_dir / "official_test_checks.json", checks)
    _write(
        official_dir / "official_test_summary.json",
        {
            "status": metrics["status"],
            "freeze_sha256": frozen["freeze_sha256"],
            "raw_accuracy": scored["raw"]["accuracy"],
            "raw_macro_f1": scored["raw"]["macro_f1"],
            "accepted_accuracy": scored["accepted"]["accuracy"],
            "accepted_coverage": scored["accepted"]["coverage"],
            "study_line": scored["study_line"],
            "test_access": access,
            "checks": checks,
        },
    )
    _write(out_dir / "official_metrics.json", metrics)
    return metrics


def _write(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")

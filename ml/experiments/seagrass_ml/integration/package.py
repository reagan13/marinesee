"""Package the frozen Phase 6 model as the v3 integration artifact."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from platform import python_version
from typing import Any

from ml.experiments.seagrass_ml.evaluation.data import read_json, sha256_file
from ml.experiments.seagrass_ml.evaluation.freeze import canonical_hash, git_commit

from . import config


def _write(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _version(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "unknown"


def _validate_frozen() -> dict[str, Any]:
    frozen = read_json(config.FROZEN_CONFIG)
    payload = {key: value for key, value in frozen.items() if key != "freeze_sha256"}
    if canonical_hash(payload) != frozen.get("freeze_sha256"):
        raise RuntimeError("frozen_config.json hash is invalid")
    for name, item in frozen["artifacts"].items():
        path = Path(item["frozen_path"])
        if not path.is_file():
            raise FileNotFoundError(path)
        if sha256_file(path) != item["sha256"]:
            raise RuntimeError(f"frozen {name} hash is invalid")
    return frozen


def _validate_official() -> tuple[dict[str, Any], dict[str, Any]]:
    metrics = read_json(config.OFFICIAL_METRICS)
    checks = read_json(config.OFFICIAL_CHECKS)
    access = read_json(config.TEST_ACCESS)
    if not checks.get("all_pass"):
        raise RuntimeError("official test checks did not all pass")
    if access.get("runs_completed") != 1:
        raise RuntimeError("official test access is not exactly one run")
    if metrics.get("freeze_sha256") != read_json(config.FROZEN_CONFIG)["freeze_sha256"]:
        raise RuntimeError("official metrics freeze hash mismatch")
    return metrics, access


def _weighted_f1(per_class: dict[str, dict[str, Any]]) -> float:
    support = sum(int(item["support"]) for item in per_class.values())
    if not support:
        return 0.0
    return sum(float(item["f1"]) * int(item["support"]) for item in per_class.values()) / support


def _metrics_document(
    frozen: dict[str, Any],
    official: dict[str, Any],
    access: dict[str, Any],
) -> dict[str, Any]:
    selected = frozen["selected_config"]
    validation = frozen["validation"]
    raw = official["raw"]
    accepted = official["accepted"]
    study = official["study_line"]
    return {
        "schema_version": config.SCHEMA_VERSION,
        "kind": "svm",
        "artifact_version": "v3",
        "source_phase": frozen["phase"],
        "candidate_id": selected["candidate_id"],
        "feature_version": selected["feature_version"],
        "feature_length": selected["feature_length"],
        "image_size": selected["image_size"],
        "seed": selected["seed"],
        "augmentation_control": selected["augmentation_control"],
        "svm": selected["svm"],
        "retake_threshold": float(selected["retake_threshold"]),
        "retake_rule": selected["retake_rule"],
        "retake_study_line_met": bool(study["accepted_study_line_met"]),
        "val_accuracy": float(validation["accuracy"]),
        "val_macro_f1": float(validation["macro_f1"]),
        "val_accepted_accuracy": float(validation["accepted_accuracy"]),
        "val_accepted_coverage": float(validation["accepted_coverage"]),
        "test_accuracy": float(raw["accuracy"]),
        "test_macro_f1": float(raw["macro_f1"]),
        "test_weighted_f1": _weighted_f1(raw["per_class"]),
        "test_accepted_accuracy": float(accepted["accuracy"]),
        "test_accepted_coverage": float(accepted["coverage"]),
        "test_accepted": int(accepted["accepted"]),
        "test_rows": int(official["counts"]["test"]),
        "study_target_accuracy": config.STUDY_TARGET,
        "study_line_met": study,
        "per_class": raw["per_class"],
        "confusion_matrix": official["confusion"],
        "official_test": {
            "freeze_sha256": frozen["freeze_sha256"],
            "accessed_at": access["accessed_at"],
            "metrics_sha256": sha256_file(config.OFFICIAL_METRICS),
        },
        "notes": [
            "Raw and accepted-photo metrics are separate.",
            "The accepted threshold was fitted on validation only.",
            "Eight trainable classes; Thalassia hemprichii is held out.",
        ],
    }


def _provenance_document(
    frozen: dict[str, Any],
    metrics: dict[str, Any],
    official: dict[str, Any],
) -> dict[str, Any]:
    manifest = read_json(config.MANIFEST)
    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "packaged_at": _utc_now(),
        "packaging_commit": git_commit(),
        "source": {
            "phase": frozen["phase"],
            "selected": frozen["selected"],
            "freeze_sha256": frozen["freeze_sha256"],
            "frozen_at": frozen["frozen_at"],
            "source_commit": frozen["commit"],
        },
        "manifest": {
            "path": str(config.MANIFEST),
            "sha256": frozen["manifest"]["sha256"],
            "split_fingerprint": frozen["manifest"]["split_fingerprint"],
        },
        "data_root": manifest["data_root"],
        "counts": {
            "train_real": 1142,
            "train_augmented": 1667,
            "val": 245,
            "test": 245,
            "augmented_copies": 525,
        },
        "feature": {
            "version": frozen["selected_config"]["feature_version"],
            "length": frozen["selected_config"]["feature_length"],
            "image_size": frozen["selected_config"]["image_size"],
            "spec_sha256": frozen["artifacts"]["feature_spec"]["sha256"],
        },
        "svm": frozen["selected_config"]["svm"],
        "threshold": {
            "retake_threshold": frozen["selected_config"]["retake_threshold"],
            "rule": frozen["selected_config"]["retake_rule"],
            "fit_scope": "validation only",
        },
        "official_test": {
            "metrics_path": str(config.OFFICIAL_METRICS),
            "metrics_sha256": sha256_file(config.OFFICIAL_METRICS),
            "checks_path": str(config.OFFICIAL_CHECKS),
            "checks_sha256": sha256_file(config.OFFICIAL_CHECKS),
            "accessed_at": official["test_access"]["accessed_at"],
            "freeze_sha256": official["freeze_sha256"],
        },
        "metrics": {
            "val_accuracy": metrics["val_accuracy"],
            "val_macro_f1": metrics["val_macro_f1"],
            "test_accuracy": metrics["test_accuracy"],
            "test_macro_f1": metrics["test_macro_f1"],
            "test_accepted_accuracy": metrics["test_accepted_accuracy"],
            "test_accepted_coverage": metrics["test_accepted_coverage"],
        },
        "environment": {
            "python": python_version(),
            "numpy": _version("numpy"),
            "scikit-learn": _version("scikit-learn"),
            "scikit-image": _version("scikit-image"),
            "scipy": _version("scipy"),
            "joblib": _version("joblib"),
        },
        "default_model_preference": "v2 (unchanged; D-020)",
    }


def build_artifact() -> dict[str, Any]:
    frozen = _validate_frozen()
    official, access = _validate_official()
    config.ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    sources = {
        "model": (config.FROZEN_DIR / "model.joblib", config.MODEL_PATH),
        "feature_spec": (config.FROZEN_DIR / "feature_spec.json", config.ARTIFACT_DIR / "feature_spec.json"),
        "label_map": (config.FROZEN_DIR / "label_map.json", config.ARTIFACT_DIR / "label_map.json"),
        "threshold": (config.FROZEN_DIR / "threshold.json", config.ARTIFACT_DIR / "threshold.json"),
    }
    copied: dict[str, Any] = {}
    for name, (source, destination) in sources.items():
        shutil.copy2(source, destination)
        copied[name] = {
            "source": str(source),
            "path": str(destination),
            "sha256": sha256_file(destination),
            "bytes": destination.stat().st_size,
        }

    metrics = _metrics_document(frozen, official, access)
    _write(config.ARTIFACT_DIR / "metrics.json", metrics)
    _write(config.ARTIFACT_DIR / "provenance.json", _provenance_document(frozen, metrics, official))

    files = {
        path.name: {"sha256": sha256_file(path), "bytes": path.stat().st_size}
        for path in sorted(config.ARTIFACT_DIR.iterdir())
        if path.is_file()
        and path.name not in {"artifact_manifest.json", "checks.json", "run_summary.json"}
    }
    _write(
        config.ARTIFACT_DIR / "artifact_manifest.json",
        {
            "schema_version": config.SCHEMA_VERSION,
            "artifact_version": "v3",
            "source_freeze_sha256": frozen["freeze_sha256"],
            "files": files,
        },
    )
    return {
        "artifact_dir": str(config.ARTIFACT_DIR),
        "model_path": str(config.MODEL_PATH),
        "model_sha256": copied["model"]["sha256"],
        "source_freeze_sha256": frozen["freeze_sha256"],
        "metrics": metrics,
        "provenance": str(config.ARTIFACT_DIR / "provenance.json"),
        "files": files,
    }


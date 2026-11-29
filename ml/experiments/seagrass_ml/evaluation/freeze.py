"""Freeze the validation-selected configuration before any test access."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config
from .data import read_json, sha256_file


def canonical_hash(document: dict[str, Any]) -> str:
    payload = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def git_commit() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=config.ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return result.stdout.strip() or "unknown"


def _copy(source: Path, destination: Path) -> dict[str, Any]:
    if not source.is_file():
        raise FileNotFoundError(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return {
        "source": str(source),
        "frozen_path": str(destination),
        "sha256": sha256_file(destination),
        "bytes": destination.stat().st_size,
    }


def freeze_selected(comparison: dict[str, Any], out_dir: Path) -> dict[str, Any]:
    selected_id = str(comparison["selected"])
    selected = next(row for row in comparison["candidates"] if row["id"] == selected_id)
    definition = config.candidate(selected_id)
    frozen_dir = out_dir / "frozen"
    frozen_model = _copy(definition.model_path, frozen_dir / "model.joblib")

    feature_spec_path = definition.artifact_dir / "feature_spec.json"
    label_map_path = definition.artifact_dir / "label_map.json"
    threshold_path = definition.artifact_dir / "threshold.json"
    feature_spec = _copy(feature_spec_path, frozen_dir / "feature_spec.json")
    label_map = _copy(label_map_path, frozen_dir / "label_map.json")
    threshold = _copy(threshold_path, frozen_dir / "threshold.json")
    threshold_doc = read_json(frozen_dir / "threshold.json")

    selected_config = {
        "candidate_id": selected_id,
        "source_phase": definition.phase,
        "condition_id": definition.condition_id,
        "feature_version": config.FEATURE_VERSION,
        "feature_length": config.FEATURE_LENGTH,
        "feature_spec": str(frozen_dir / "feature_spec.json"),
        "augmentation_control": config.AUGMENTATION_CONTROL,
        "image_size": config.IMAGE_SIZE,
        "seed": config.SEED,
        "svm": {
            **config.CONTROL_PARAMS,
            "probability": True,
        },
        "retake_threshold": float(threshold_doc["retake_threshold"]),
        "retake_rule": str(threshold_doc["retake_rule"]),
        "label_map": str(frozen_dir / "label_map.json"),
        "model": str(frozen_dir / "model.joblib"),
        "validation_accuracy": float(selected["validation"]["accuracy"]),
        "validation_macro_f1": float(selected["validation"]["macro_f1"]),
    }
    (frozen_dir / "selected_config.json").write_text(
        json.dumps(selected_config, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    payload = {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "frozen_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "commit": git_commit(),
        "selected": selected_id,
        "selected_config": selected_config,
        "manifest": {
            "path": str(config.DEFAULT_MANIFEST),
            "sha256": config.EXPECTED_MANIFEST_SHA256,
            "split_fingerprint": config.EXPECTED_SPLIT_FINGERPRINT,
        },
        "feature_cache": {
            "path": str(config.PHASE4_CACHE),
            "sha256": sha256_file(config.PHASE4_CACHE),
        },
        "artifacts": {
            "model": frozen_model,
            "feature_spec": feature_spec,
            "label_map": label_map,
            "threshold": threshold,
        },
        "validation": {
            "accuracy": selected["validation"]["accuracy"],
            "macro_f1": selected["validation"]["macro_f1"],
            "train_val_gap_macro_f1": selected["train_val_gap_macro_f1"],
            "accepted_accuracy": selected["threshold"]["val_accepted_accuracy"],
            "accepted_coverage": selected["threshold"]["val_accepted_coverage"],
        },
        "test_access": config.TEST_ACCESS,
        "official_test": {
            "status": "PENDING",
            "blocked_by": "Separate written test-access authorization after this freeze.",
            "runs_completed": 0,
        },
    }
    frozen_config = {**payload, "freeze_sha256": canonical_hash(payload)}
    (out_dir / "frozen_config.json").write_text(
        json.dumps(frozen_config, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return frozen_config

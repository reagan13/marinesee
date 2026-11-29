"""Frozen-manifest binding for Phase 3 (test rows counted, never loaded)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ml.experiments.seagrass_ml.imbalance.binding import abs_path, bind_manifest as _bind

from . import config


def bind_manifest(manifest_path: Path, data_root: Path) -> dict[str, Any]:
    binding = _bind(manifest_path, data_root)
    if binding["test_rows_counted"] != config.EXPECTED_COUNTS["test"]:
        raise RuntimeError("test row count does not match the frozen manifest")
    if binding["test_rows_loaded"] != 0:
        raise RuntimeError("Phase 3 must not load test rows")
    train_paths = {row["rel_path"].lower() for row in binding["train_rows"]}
    val_paths = {row["rel_path"].lower() for row in binding["val_rows"]}
    test_paths = {row["rel_path"].lower() for row in binding["test_rows"]}
    if train_paths & val_paths or train_paths & test_paths or val_paths & test_paths:
        raise RuntimeError("frozen manifest splits overlap")
    return binding


__all__ = ["abs_path", "bind_manifest"]

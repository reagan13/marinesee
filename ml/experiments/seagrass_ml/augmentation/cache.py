"""Phase 3 cache I/O and read-only validation of the Phase 2 cache.

Only train/validation features are read from Phase 2. The cache has no test key
and no test feature array; Phase 3 writes its own cache under phase-03.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from . import config
from .bundle import Bundle, Extras

FORBIDDEN_CACHE_KEYS = ("test", "x_test", "test_features", "test_rel_paths")


def phase2_arrays(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(path)
    data = np.load(path, allow_pickle=False)
    keys = set(data.files)
    if any("test" in key for key in keys):
        raise RuntimeError(f"Phase 2 cache contains a test key: {sorted(keys)}")
    if (
        str(data["feature_version"]) != config.FEATURE_VERSION
        or int(data["image_size"]) != config.IMAGE_SIZE
        or int(data["seed"]) != config.SEED
    ):
        raise RuntimeError("Phase 2 cache has stale feature/seed metadata")
    if (
        str(data["manifest_sha256"]) != config.EXPECTED_MANIFEST_SHA256
        or str(data["split_fingerprint"]) != config.EXPECTED_SPLIT_FINGERPRINT
    ):
        raise RuntimeError("Phase 2 cache has stale manifest binding")
    shapes = {
        "x_train_real": (config.EXPECTED_COUNTS["train_real"], config.FEATURE_LENGTH),
        "x_val": (config.EXPECTED_COUNTS["val"], config.FEATURE_LENGTH),
        "x_base_extra": (
            config.EXPECTED_COUNTS["train_base_augmented"] - config.EXPECTED_COUNTS["train_real"],
            config.FEATURE_LENGTH,
        ),
    }
    for name, shape in shapes.items():
        if tuple(data[name].shape) != shape:
            raise RuntimeError(f"Phase 2 cache {name} shape {data[name].shape} != {shape}")
    if len(data["train_rel_paths"]) != config.EXPECTED_COUNTS["train_real"]:
        raise RuntimeError("Phase 2 cache train_rel_paths length mismatch")
    if len(data["val_rel_paths"]) != config.EXPECTED_COUNTS["val"]:
        raise RuntimeError("Phase 2 cache val_rel_paths length mismatch")
    return {key: data[key] for key in data.files}


def save(path: Path, bundle: Bundle) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays: dict[str, Any] = {
        "feature_version": np.array(bundle.feature_version),
        "image_size": np.array(bundle.image_size),
        "manifest_sha256": np.array(bundle.manifest_sha256),
        "split_fingerprint": np.array(bundle.split_fingerprint),
        "seed": np.array(bundle.seed),
        "train_rel_paths": np.array(bundle.train_rel_paths, dtype=str),
        "train_labels": np.array(bundle.train_labels, dtype=str),
        "x_train_real": bundle.x_train_real,
        "val_rel_paths": np.array(bundle.val_rel_paths, dtype=str),
        "val_labels": np.array(bundle.val_labels, dtype=str),
        "x_val": bundle.x_val,
        "counts_json": np.array(json.dumps(bundle.counts, sort_keys=True)),
        "provenance_json": np.array(json.dumps(bundle.provenance, sort_keys=True)),
    }
    for condition_id, extra in bundle.extras.items():
        arrays[f"labels__{condition_id}"] = np.array(extra.labels, dtype=str)
        arrays[f"source__{condition_id}"] = np.array(extra.source, dtype=int)
        arrays[f"kind__{condition_id}"] = np.array(extra.kind, dtype=str)
        arrays[f"x__{condition_id}"] = extra.x
    np.savez_compressed(path, **arrays)


def load(path: Path) -> Bundle:
    data = np.load(path, allow_pickle=False)
    if any("test" in key for key in data.files):
        raise RuntimeError(f"Phase 3 cache has a test key: {data.files}")
    if (
        str(data["feature_version"]) != config.FEATURE_VERSION
        or int(data["image_size"]) != config.IMAGE_SIZE
        or int(data["seed"]) != config.SEED
        or str(data["manifest_sha256"]) != config.EXPECTED_MANIFEST_SHA256
        or str(data["split_fingerprint"]) != config.EXPECTED_SPLIT_FINGERPRINT
    ):
        raise RuntimeError("Phase 3 cache metadata is stale")
    extras = {
        condition_id: Extras(
            labels=[str(v) for v in data[f"labels__{condition_id}"]],
            source=[int(v) for v in data[f"source__{condition_id}"]],
            kind=[str(v) for v in data[f"kind__{condition_id}"]],
            x=data[f"x__{condition_id}"],
        )
        for condition_id in config.CONDITION_IDS
    }
    return Bundle(
        feature_version=str(data["feature_version"]),
        image_size=int(data["image_size"]),
        manifest_sha256=str(data["manifest_sha256"]),
        split_fingerprint=str(data["split_fingerprint"]),
        seed=int(data["seed"]),
        train_rel_paths=[str(v) for v in data["train_rel_paths"]],
        train_labels=[str(v) for v in data["train_labels"]],
        x_train_real=data["x_train_real"],
        val_rel_paths=[str(v) for v in data["val_rel_paths"]],
        val_labels=[str(v) for v in data["val_labels"]],
        x_val=data["x_val"],
        extras=extras,
        counts=json.loads(str(data["counts_json"])),
        provenance=json.loads(str(data["provenance_json"])),
    )

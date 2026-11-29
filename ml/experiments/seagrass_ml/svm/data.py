"""Load the approved v3/A2 features from the read-only Phase 4 cache.

The test split is never opened. Only its count is read from the Phase 1 manifest.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from . import config

FORBIDDEN_CACHE_KEYS = ("test", "x_test", "test_features", "test_rel_paths")
REQUIRED_CACHE_KEYS = {
    "manifest_sha256",
    "split_fingerprint",
    "seed",
    "image_size",
    "train_labels",
    "val_labels",
    "a2_labels",
    "x_v3_train_real",
    "x_v3_train_a2",
    "x_v3_val",
}


def digest(array: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


@dataclass
class Bundle:
    manifest_sha256: str
    split_fingerprint: str
    seed: int
    image_size: int
    feature_version: str
    feature_length: int
    x_train_real: np.ndarray
    x_train_a2: np.ndarray
    x_train: np.ndarray
    y_train: np.ndarray
    x_val: np.ndarray
    y_val: np.ndarray
    counts: dict[str, Any]
    provenance: dict[str, Any]


def load_bundle(manifest_path: Path, cache_path: Path) -> Bundle:
    if not manifest_path.is_file():
        raise FileNotFoundError(f"manifest not found: {manifest_path}")
    if not cache_path.is_file():
        raise FileNotFoundError(f"Phase 4 cache not found: {cache_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("manifest_sha256") != config.EXPECTED_MANIFEST_SHA256:
        raise RuntimeError("manifest hash does not match the frozen value")
    if manifest.get("split_fingerprint") != config.EXPECTED_SPLIT_FINGERPRINT:
        raise RuntimeError("split fingerprint does not match the frozen value")

    selected = [row for row in manifest.get("files", []) if row.get("decision") == "selected"]
    test_rows = [row for row in selected if row.get("split") == "test"]
    if len(test_rows) != config.EXPECTED_COUNTS["test"]:
        raise RuntimeError(f"test count {len(test_rows)} != {config.EXPECTED_COUNTS['test']}")

    cache = np.load(cache_path, allow_pickle=False)
    keys = set(cache.files)
    if any("test" in key.lower() for key in keys):
        raise RuntimeError(f"Phase 4 cache contains a test key: {sorted(keys)}")
    missing = REQUIRED_CACHE_KEYS - keys
    if missing:
        raise RuntimeError(f"Phase 4 cache missing keys: {sorted(missing)}")
    if str(cache["manifest_sha256"]) != config.EXPECTED_MANIFEST_SHA256:
        raise RuntimeError("cache manifest hash is stale")
    if str(cache["split_fingerprint"]) != config.EXPECTED_SPLIT_FINGERPRINT:
        raise RuntimeError("cache split fingerprint is stale")
    if int(cache["seed"]) != config.SEED or int(cache["image_size"]) != config.IMAGE_SIZE:
        raise RuntimeError("cache seed/image size is stale")

    x_train_real = np.asarray(cache["x_v3_train_real"], dtype=np.float64)
    x_train_a2 = np.asarray(cache["x_v3_train_a2"], dtype=np.float64)
    x_val = np.asarray(cache["x_v3_val"], dtype=np.float64)
    expected_shapes = {
        "x_v3_train_real": (config.EXPECTED_COUNTS["train_real"], config.FEATURE_LENGTH),
        "x_v3_train_a2": (config.EXPECTED_COUNTS["augmented_copies"], config.FEATURE_LENGTH),
        "x_v3_val": (config.EXPECTED_COUNTS["val"], config.FEATURE_LENGTH),
    }
    for name, shape in expected_shapes.items():
        if tuple(cache[name].shape) != shape:
            raise RuntimeError(f"cache {name} shape {cache[name].shape} != {shape}")

    train_labels = np.asarray([str(value) for value in cache["train_labels"]], dtype=str)
    a2_labels = np.asarray([str(value) for value in cache["a2_labels"]], dtype=str)
    val_labels = np.asarray([str(value) for value in cache["val_labels"]], dtype=str)
    if len(train_labels) != len(x_train_real) or len(a2_labels) != len(x_train_a2):
        raise RuntimeError("train labels do not match train feature rows")
    if len(val_labels) != len(x_val):
        raise RuntimeError("validation labels do not match validation feature rows")

    x_train = np.vstack((x_train_real, x_train_a2))
    y_train = np.concatenate((train_labels, a2_labels))
    if len(y_train) != config.EXPECTED_COUNTS["train_augmented"]:
        raise RuntimeError(f"train total {len(y_train)} != {config.EXPECTED_COUNTS['train_augmented']}")

    counts = {
        "train_real": len(x_train_real),
        "augmented_copies": len(x_train_a2),
        "train_total": len(y_train),
        "val": len(x_val),
        "test_counted": len(test_rows),
        "test_loaded": 0,
        "train_real_by_class": dict(sorted(Counter(train_labels.tolist()).items())),
        "train_total_by_class": dict(sorted(Counter(y_train.tolist()).items())),
        "val_by_class": dict(sorted(Counter(val_labels.tolist()).items())),
    }
    provenance = {
        "manifest": str(manifest_path),
        "phase4_cache": str(cache_path),
        "phase4_cache_keys": sorted(keys),
        "feature_version": config.FEATURE_VERSION,
        "augmentation_control": config.AUGMENTATION_CONTROL,
        "test_rows_counted": len(test_rows),
        "test_rows_loaded": 0,
        "train_features_digest": digest(x_train),
        "val_features_digest": digest(x_val),
    }
    return Bundle(
        manifest_sha256=str(cache["manifest_sha256"]),
        split_fingerprint=str(cache["split_fingerprint"]),
        seed=int(cache["seed"]),
        image_size=int(cache["image_size"]),
        feature_version=config.FEATURE_VERSION,
        feature_length=config.FEATURE_LENGTH,
        x_train_real=x_train_real,
        x_train_a2=x_train_a2,
        x_train=x_train,
        y_train=y_train,
        x_val=x_val,
        y_val=val_labels,
        counts=counts,
        provenance=provenance,
    )

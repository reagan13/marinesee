"""Phase 4 feature cache: reuse Phase 3 v3/A2 arrays, add v4 and masked v3.

The Phase 3 cache is read-only. Test rows are never opened; only the manifest
counts are used.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from ml.src.augment import augment_rgb
from ml.src.preprocess import load_prepared

from . import candidates, config

CACHE_VERSION = "phase4-feature-cache-1.0"
FORBIDDEN_CACHE_KEYS = ("test", "x_test", "test_features", "test_rel_paths")


def abs_path(data_root: Path, rel_path: str) -> Path:
    return (data_root / rel_path).resolve()


def digest(array: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def _rgb(value: np.ndarray) -> np.ndarray:
    if value.ndim == 2:
        return np.stack((value, value, value), axis=-1)
    if value.ndim != 3 or value.shape[2] != 3:
        raise ValueError(f"expected RGB image, got {value.shape}")
    return value


def _load_phase3(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Phase 3 cache not found: {path}")
    data = np.load(path, allow_pickle=False)
    keys = set(data.files)
    if any("test" in key for key in keys):
        raise RuntimeError(f"Phase 3 cache contains a test key: {sorted(keys)}")
    if (
        str(data["feature_version"]) != config.FEATURE_VERSION
        or int(data["image_size"]) != config.IMAGE_SIZE
        or int(data["seed"]) != config.SEED
        or str(data["manifest_sha256"]) != config.EXPECTED_MANIFEST_SHA256
        or str(data["split_fingerprint"]) != config.EXPECTED_SPLIT_FINGERPRINT
    ):
        raise RuntimeError("Phase 3 cache metadata is stale")
    required = {
        "x_train_real",
        "train_labels",
        "train_rel_paths",
        "x_val",
        "val_labels",
        "val_rel_paths",
        "x__A2_current",
        "labels__A2_current",
        "source__A2_current",
        "kind__A2_current",
    }
    missing = required - keys
    if missing:
        raise RuntimeError(f"Phase 3 cache missing keys: {sorted(missing)}")
    shapes = {
        "x_train_real": (config.EXPECTED_COUNTS["train_real"], config.FEATURE_LENGTH),
        "x_val": (config.EXPECTED_COUNTS["val"], config.FEATURE_LENGTH),
        "x__A2_current": (
            config.EXPECTED_COUNTS["train_base_augmented"] - config.EXPECTED_COUNTS["train_real"],
            config.FEATURE_LENGTH,
        ),
    }
    for name, shape in shapes.items():
        if tuple(data[name].shape) != shape:
            raise RuntimeError(f"Phase 3 cache {name} shape {data[name].shape} != {shape}")
    return {
        "x_train_real": np.asarray(data["x_train_real"], dtype=np.float64),
        "train_labels": [str(value) for value in data["train_labels"]],
        "train_rel_paths": [str(value) for value in data["train_rel_paths"]],
        "x_val": np.asarray(data["x_val"], dtype=np.float64),
        "val_labels": [str(value) for value in data["val_labels"]],
        "val_rel_paths": [str(value) for value in data["val_rel_paths"]],
        "x_a2": np.asarray(data["x__A2_current"], dtype=np.float64),
        "a2_labels": [str(value) for value in data["labels__A2_current"]],
        "a2_source": [int(value) for value in data["source__A2_current"]],
        "a2_kind": [str(value) for value in data["kind__A2_current"]],
    }


@dataclass
class FeatureBundle:
    manifest_sha256: str
    split_fingerprint: str
    seed: int
    image_size: int
    train_rel_paths: list[str]
    train_labels: list[str]
    val_rel_paths: list[str]
    val_labels: list[str]
    x_v3_train_real: np.ndarray
    x_v4_train_real: np.ndarray
    x_masked_train_real: np.ndarray
    x_v3_train_a2: np.ndarray
    x_v4_train_a2: np.ndarray
    x_masked_train_a2: np.ndarray
    x_v3_val: np.ndarray
    x_v4_val: np.ndarray
    x_masked_val: np.ndarray
    a2_labels: list[str]
    a2_source: list[int]
    a2_kind: list[str]
    counts: dict[str, Any]
    provenance: dict[str, Any] = field(default_factory=dict)

    def source_arrays(self, source: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        if source == "v3":
            return self.x_v3_train_real, self.x_v3_train_a2, self.x_v3_val
        if source == "v4_morph":
            return self.x_v4_train_real, self.x_v4_train_a2, self.x_v4_val
        if source == "v3_masked_bg":
            return self.x_masked_train_real, self.x_masked_train_a2, self.x_masked_val
        raise KeyError(source)

    @property
    def y_train_real(self) -> np.ndarray:
        return np.asarray(self.train_labels, dtype=str)

    @property
    def y_train_a2(self) -> np.ndarray:
        return np.asarray(self.a2_labels, dtype=str)

    @property
    def y_train_all(self) -> np.ndarray:
        return np.concatenate((self.y_train_real, self.y_train_a2))

    @property
    def y_val(self) -> np.ndarray:
        return np.asarray(self.val_labels, dtype=str)


def _load_images(data_root: Path, rows: list[dict[str, Any]]) -> list[np.ndarray]:
    images: list[np.ndarray] = []
    for row in rows:
        images.append(_rgb(load_prepared(abs_path(data_root, row["rel_path"]), size=config.IMAGE_SIZE)))
        if len(images) % 300 == 0:
            print(f"loaded {len(images)} prepared images", flush=True)
    return images


def _featurize(images: list[np.ndarray], source: str) -> np.ndarray:
    out = np.vstack([candidates.extract_source(image, source) for image in images])
    return np.asarray(out, dtype=np.float64)


def _augmented_images(
    train_images: list[np.ndarray], source: list[int], kind: list[str]
) -> list[np.ndarray]:
    return [augment_rgb(train_images[index], item) for index, item in zip(source, kind)]


def build_features(data_root: Path, binding: dict[str, Any]) -> FeatureBundle:
    phase3 = _load_phase3(config.PHASE3_CACHE)
    train_images = _load_images(data_root, binding["train_rows"])
    val_images = _load_images(data_root, binding["val_rows"])
    if len(train_images) != len(phase3["train_labels"]):
        raise RuntimeError("train image count does not match Phase 3 cache labels")
    if len(val_images) != len(phase3["val_labels"]):
        raise RuntimeError("validation image count does not match Phase 3 cache labels")

    x_v4_train_real = _featurize(train_images, "v4_morph")
    x_masked_train_real = _featurize(train_images, "v3_masked_bg")
    x_v4_val = _featurize(val_images, "v4_morph")
    x_masked_val = _featurize(val_images, "v3_masked_bg")

    augmented = _augmented_images(train_images, phase3["a2_source"], phase3["a2_kind"])
    x_v4_train_a2 = _featurize(augmented, "v4_morph")
    x_masked_train_a2 = _featurize(augmented, "v3_masked_bg")

    if not np.array_equal(x_v4_train_real[:, : config.FEATURE_LENGTH], phase3["x_train_real"]):
        raise RuntimeError("v4 real-train base block does not match Phase 3 v3 features")
    if not np.array_equal(x_v4_val[:, : config.FEATURE_LENGTH], phase3["x_val"]):
        raise RuntimeError("v4 validation base block does not match Phase 3 v3 features")
    if not np.array_equal(x_v4_train_a2[:, : config.FEATURE_LENGTH], phase3["x_a2"]):
        raise RuntimeError("v4 A2 base block does not match Phase 3 v3 features")

    counts = {
        "train_real": len(train_images),
        "train_augmented": len(train_images) + len(augmented),
        "val": len(val_images),
        "test": len(binding["test_rows"]),
        "train_real_by_class": dict(sorted(Counter(phase3["train_labels"]).items())),
        "train_augmented_by_class": dict(sorted(Counter(phase3["a2_labels"]).items())),
        "val_by_class": dict(sorted(Counter(phase3["val_labels"]).items())),
        "a2_copies": len(augmented),
        "augmentation_control": config.AUGMENTATION_CONTROL,
    }
    provenance = {
        "phase3_cache": str(config.PHASE3_CACHE),
        "feature_source": "phase3 v3 cache plus Phase 4 v4/masked features",
        "test_rows_counted": len(binding["test_rows"]),
        "test_rows_loaded": 0,
        "v4_base_block_matches_phase3": True,
        "v4_a2_block_matches_phase3": True,
        "masked_background_rule": "non-plant mask pixels replaced per channel by the local border median",
        "a2_reconstructed_with": "ml.src.preprocess.augment_rgb",
    }
    return FeatureBundle(
        manifest_sha256=binding["manifest"]["manifest_sha256"],
        split_fingerprint=binding["manifest"]["split_fingerprint"],
        seed=config.SEED,
        image_size=config.IMAGE_SIZE,
        train_rel_paths=phase3["train_rel_paths"],
        train_labels=phase3["train_labels"],
        val_rel_paths=phase3["val_rel_paths"],
        val_labels=phase3["val_labels"],
        x_v3_train_real=phase3["x_train_real"],
        x_v4_train_real=x_v4_train_real,
        x_masked_train_real=x_masked_train_real,
        x_v3_train_a2=phase3["x_a2"],
        x_v4_train_a2=x_v4_train_a2,
        x_masked_train_a2=x_masked_train_a2,
        x_v3_val=phase3["x_val"],
        x_v4_val=x_v4_val,
        x_masked_val=x_masked_val,
        a2_labels=phase3["a2_labels"],
        a2_source=phase3["a2_source"],
        a2_kind=phase3["a2_kind"],
        counts=counts,
        provenance=provenance,
    )


def train_and_val(
    bundle: FeatureBundle, condition: config.FeatureCondition
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    x_real, x_a2, x_val = bundle.source_arrays(condition.source)
    x_train = np.vstack((x_real, x_a2))
    x_val = candidates.prepare_input(x_val, condition)
    x_train = candidates.prepare_input(x_train, condition)
    return x_train, bundle.y_train_all, x_val, bundle.y_val


def save(path: Path, bundle: FeatureBundle) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        cache_version=np.array(CACHE_VERSION),
        image_size=np.array(bundle.image_size),
        manifest_sha256=np.array(bundle.manifest_sha256),
        split_fingerprint=np.array(bundle.split_fingerprint),
        seed=np.array(bundle.seed),
        train_rel_paths=np.array(bundle.train_rel_paths, dtype=str),
        train_labels=np.array(bundle.train_labels, dtype=str),
        val_rel_paths=np.array(bundle.val_rel_paths, dtype=str),
        val_labels=np.array(bundle.val_labels, dtype=str),
        x_v3_train_real=bundle.x_v3_train_real,
        x_v4_train_real=bundle.x_v4_train_real,
        x_masked_train_real=bundle.x_masked_train_real,
        x_v3_train_a2=bundle.x_v3_train_a2,
        x_v4_train_a2=bundle.x_v4_train_a2,
        x_masked_train_a2=bundle.x_masked_train_a2,
        x_v3_val=bundle.x_v3_val,
        x_v4_val=bundle.x_v4_val,
        x_masked_val=bundle.x_masked_val,
        a2_labels=np.array(bundle.a2_labels, dtype=str),
        a2_source=np.array(bundle.a2_source, dtype=int),
        a2_kind=np.array(bundle.a2_kind, dtype=str),
        counts_json=np.array(json.dumps(bundle.counts, sort_keys=True)),
        provenance_json=np.array(json.dumps(bundle.provenance, sort_keys=True)),
    )


def load(path: Path) -> FeatureBundle:
    data = np.load(path, allow_pickle=False)
    keys = set(data.files)
    if any("test" in key for key in keys):
        raise RuntimeError(f"Phase 4 cache contains a test key: {sorted(keys)}")
    if (
        str(data["cache_version"]) != CACHE_VERSION
        or int(data["image_size"]) != config.IMAGE_SIZE
        or int(data["seed"]) != config.SEED
        or str(data["manifest_sha256"]) != config.EXPECTED_MANIFEST_SHA256
        or str(data["split_fingerprint"]) != config.EXPECTED_SPLIT_FINGERPRINT
    ):
        raise RuntimeError("Phase 4 cache metadata is stale")
    return FeatureBundle(
        manifest_sha256=str(data["manifest_sha256"]),
        split_fingerprint=str(data["split_fingerprint"]),
        seed=int(data["seed"]),
        image_size=int(data["image_size"]),
        train_rel_paths=[str(value) for value in data["train_rel_paths"]],
        train_labels=[str(value) for value in data["train_labels"]],
        val_rel_paths=[str(value) for value in data["val_rel_paths"]],
        val_labels=[str(value) for value in data["val_labels"]],
        x_v3_train_real=np.asarray(data["x_v3_train_real"], dtype=np.float64),
        x_v4_train_real=np.asarray(data["x_v4_train_real"], dtype=np.float64),
        x_masked_train_real=np.asarray(data["x_masked_train_real"], dtype=np.float64),
        x_v3_train_a2=np.asarray(data["x_v3_train_a2"], dtype=np.float64),
        x_v4_train_a2=np.asarray(data["x_v4_train_a2"], dtype=np.float64),
        x_masked_train_a2=np.asarray(data["x_masked_train_a2"], dtype=np.float64),
        x_v3_val=np.asarray(data["x_v3_val"], dtype=np.float64),
        x_v4_val=np.asarray(data["x_v4_val"], dtype=np.float64),
        x_masked_val=np.asarray(data["x_masked_val"], dtype=np.float64),
        a2_labels=[str(value) for value in data["a2_labels"]],
        a2_source=[int(value) for value in data["a2_source"]],
        a2_kind=[str(value) for value in data["a2_kind"]],
        counts=json.loads(str(data["counts_json"])),
        provenance=json.loads(str(data["provenance_json"])),
    )


def build_or_load(
    data_root: Path, binding: dict[str, Any], out_dir: Path, *, reuse_cache: bool = True
) -> tuple[FeatureBundle, dict[str, Any]]:
    cache_path = out_dir / "features_cache.npz"
    if reuse_cache and cache_path.is_file():
        bundle = load(cache_path)
        print(f"loaded Phase 4 feature cache {cache_path}", flush=True)
        return bundle, {"source": "phase4_cache", "path": str(cache_path)}
    bundle = build_features(data_root, binding)
    save(cache_path, bundle)
    return bundle, {"source": "built", "path": str(cache_path)}

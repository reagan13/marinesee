"""Feature loading/caching for the frozen train and validation rows.

Only manifest train/val rows are loaded. No test image is opened or featurized.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from ml.src.augment import CURATED_KINDS, augment_train
from ml.src.features import extract_vector
from ml.src.preprocess import augment_rgb, load_prepared

from . import config
from .binding import abs_path


@dataclass
class FeatureBundle:
    feature_version: str
    image_size: int
    manifest_sha256: str
    split_fingerprint: str
    seed: int
    train_rel_paths: list[str]
    train_labels: list[str]
    x_train_real: np.ndarray
    base_extra_labels: list[str]
    x_base_extra: np.ndarray
    val_rel_paths: list[str]
    val_labels: list[str]
    x_val: np.ndarray
    target_extra_labels: list[str]
    target_extra_source: list[int]
    target_extra_kind: list[str]
    x_target_extra: np.ndarray
    counts: dict[str, Any] = field(default_factory=dict)

    def base_augmented(self) -> tuple[np.ndarray, list[str]]:
        x = np.vstack([self.x_train_real, self.x_base_extra])
        labels = list(self.train_labels) + list(self.base_extra_labels)
        return x, labels


def featurize(images: list[np.ndarray], tag: str) -> np.ndarray:
    if not images:
        return np.zeros((0, config.FEATURE_LENGTH), dtype=np.float64)
    print(f"featurize {tag}: {len(images)} images", flush=True)
    rows = []
    for index, image in enumerate(images, start=1):
        rows.append(extract_vector(image, version=config.FEATURE_VERSION))
        if index % 250 == 0 or index == len(images):
            print(f"  {tag} {index}/{len(images)}", flush=True)
    return np.stack(rows, axis=0)


def _load_images(data_root: Path, rows: list[dict[str, Any]], tag: str) -> list[np.ndarray]:
    print(f"load {tag}: {len(rows)} images", flush=True)
    return [load_prepared(abs_path(data_root, r["rel_path"]), size=config.IMAGE_SIZE) for r in rows]


def targeted_copy_plan(
    real_labels: list[str],
    base_counts: dict[str, int],
    *,
    target_classes: tuple[str, ...] = config.TARGETED_CLASSES,
    target_per_class: int = config.TARGETED_PER_CLASS,
    max_extra: int = config.MAX_EXTRA_COPIES_PER_PHOTO,
    seed: int = config.SEED,
) -> tuple[list[tuple[int, int, str]], dict[str, Any]]:
    """Deterministic (real_index, kind_index, label) copy plan. No images needed."""
    rng = np.random.default_rng(seed)
    plan: list[tuple[int, int, str]] = []
    per_class: dict[str, Any] = {}
    for label in sorted(target_classes):
        idxs = [i for i, value in enumerate(real_labels) if value == label]
        base = int(base_counts.get(label, 0))
        need = max(0, target_per_class - base)
        assigned = [0] * len(idxs)
        made = 0
        cursor = 0
        if idxs and need > 0:
            while made < need:
                if assigned[cursor] < max_extra:
                    assigned[cursor] += 1
                    made += 1
                cursor = (cursor + 1) % len(idxs)
                if made < need and all(count >= max_extra for count in assigned):
                    break
        extra = 0
        for pos, real_index in enumerate(idxs):
            count = assigned[pos]
            if count == 0:
                continue
            picked = sorted(int(k) for k in rng.choice(len(CURATED_KINDS), size=count, replace=False))
            for kind_index in picked:
                plan.append((real_index, kind_index, label))
                extra += 1
        per_class[label] = {
            "real": len(idxs),
            "base_augmented": base,
            "target": target_per_class,
            "requested_extra": need,
            "extra": extra,
            "achieved_total": base + extra,
            "reachable": base + extra >= target_per_class,
        }
    return plan, per_class


def build_features(data_root: Path, binding: dict[str, Any]) -> FeatureBundle:
    train_rows = binding["train_rows"]
    val_rows = binding["val_rows"]
    train_labels = [r["label_slug"] for r in train_rows]
    val_labels = [r["label_slug"] for r in val_rows]
    train_images = _load_images(data_root, train_rows, "train")
    val_images = _load_images(data_root, val_rows, "val")

    x_train_real = featurize(train_images, "train_real")
    x_val = featurize(val_images, "val")

    aug_images, aug_labels = augment_train(train_images, train_labels, seed=config.SEED)
    base_extra_images = aug_images[len(train_images) :]
    base_extra_labels = list(aug_labels[len(train_labels) :])
    x_base_extra = featurize(base_extra_images, "base_extra")

    base_counts = dict(Counter(list(train_labels) + base_extra_labels))
    plan, per_class_plan = targeted_copy_plan(train_labels, base_counts)
    target_images = [augment_rgb(train_images[real_index], CURATED_KINDS[kind_index]) for real_index, kind_index, _ in plan]
    target_labels = [label for _, _, label in plan]
    x_target_extra = featurize(target_images, "target_extra")

    return FeatureBundle(
        feature_version=config.FEATURE_VERSION,
        image_size=config.IMAGE_SIZE,
        manifest_sha256=binding["manifest"]["manifest_sha256"],
        split_fingerprint=binding["manifest"]["split_fingerprint"],
        seed=config.SEED,
        train_rel_paths=[r["rel_path"] for r in train_rows],
        train_labels=train_labels,
        x_train_real=x_train_real,
        base_extra_labels=base_extra_labels,
        x_base_extra=x_base_extra,
        val_rel_paths=[r["rel_path"] for r in val_rows],
        val_labels=val_labels,
        x_val=x_val,
        target_extra_labels=target_labels,
        target_extra_source=[int(real_index) for real_index, _, _ in plan],
        target_extra_kind=[CURATED_KINDS[kind_index] for _, kind_index, _ in plan],
        x_target_extra=x_target_extra,
        counts={
            "real_by_class": dict(sorted(Counter(train_labels).items())),
            "base_augmented_by_class": dict(sorted(base_counts.items())),
            "base_extra_by_class": dict(sorted(Counter(base_extra_labels).items())),
            "target_extra_by_class": dict(sorted(Counter(target_labels).items())),
            "val_by_class": dict(sorted(Counter(val_labels).items())),
            "target_plan": per_class_plan,
        },
    )


def save_features_cache(path: Path, bundle: FeatureBundle) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        feature_version=np.array(bundle.feature_version),
        image_size=np.array(bundle.image_size),
        manifest_sha256=np.array(bundle.manifest_sha256),
        split_fingerprint=np.array(bundle.split_fingerprint),
        seed=np.array(bundle.seed),
        train_rel_paths=np.array(bundle.train_rel_paths, dtype=str),
        train_labels=np.array(bundle.train_labels, dtype=str),
        x_train_real=bundle.x_train_real,
        base_extra_labels=np.array(bundle.base_extra_labels, dtype=str),
        x_base_extra=bundle.x_base_extra,
        val_rel_paths=np.array(bundle.val_rel_paths, dtype=str),
        val_labels=np.array(bundle.val_labels, dtype=str),
        x_val=bundle.x_val,
        target_extra_labels=np.array(bundle.target_extra_labels, dtype=str),
        target_extra_source=np.array(bundle.target_extra_source, dtype=int),
        target_extra_kind=np.array(bundle.target_extra_kind, dtype=str),
        x_target_extra=bundle.x_target_extra,
        counts_json=np.array(json.dumps(bundle.counts, sort_keys=True)),
    )


def load_features_cache(path: Path) -> FeatureBundle:
    data = np.load(path, allow_pickle=False)
    return FeatureBundle(
        feature_version=str(data["feature_version"]),
        image_size=int(data["image_size"]),
        manifest_sha256=str(data["manifest_sha256"]),
        split_fingerprint=str(data["split_fingerprint"]),
        seed=int(data["seed"]),
        train_rel_paths=[str(x) for x in data["train_rel_paths"]],
        train_labels=[str(x) for x in data["train_labels"]],
        x_train_real=data["x_train_real"],
        base_extra_labels=[str(x) for x in data["base_extra_labels"]],
        x_base_extra=data["x_base_extra"],
        val_rel_paths=[str(x) for x in data["val_rel_paths"]],
        val_labels=[str(x) for x in data["val_labels"]],
        x_val=data["x_val"],
        target_extra_labels=[str(x) for x in data["target_extra_labels"]],
        target_extra_source=[int(x) for x in data["target_extra_source"]],
        target_extra_kind=[str(x) for x in data["target_extra_kind"]],
        x_target_extra=data["x_target_extra"],
        counts=json.loads(str(data["counts_json"])),
    )


def prepare_features(
    data_root: Path, binding: dict[str, Any], out_dir: Path, *, reuse_cache: bool = True
) -> tuple[FeatureBundle, dict[str, Any]]:
    cache_path = out_dir / "features_cache.npz"
    if reuse_cache and cache_path.is_file():
        bundle = load_features_cache(cache_path)
        if (
            bundle.manifest_sha256 == binding["manifest"]["manifest_sha256"]
            and bundle.split_fingerprint == binding["manifest"]["split_fingerprint"]
            and bundle.feature_version == config.FEATURE_VERSION
        ):
            print(f"loaded feature cache {cache_path}", flush=True)
            return bundle, {"source": "cache", "path": str(cache_path)}
        print("feature cache stale; rebuilding", flush=True)
    print("building features (test is never loaded)", flush=True)
    bundle = build_features(data_root, binding)
    save_features_cache(cache_path, bundle)
    return bundle, {"source": "built", "path": str(cache_path)}


def load_phase1_reference(path: Path = config.PHASE1_METRICS) -> dict[str, Any]:
    metrics = json.loads(path.read_text(encoding="utf-8"))
    report = metrics["val_report"]
    per_class = {
        name: {
            "precision": float(values["precision"]),
            "recall": float(values["recall"]),
            "f1": float(values["f1-score"]),
            "support": int(values["support"]),
        }
        for name, values in report.items()
        if isinstance(values, dict) and name not in ("macro avg", "weighted avg")
    }
    return {
        "path": str(path),
        "val_accuracy": float(metrics["val_accuracy"]),
        "val_macro_f1": float(report["macro avg"]["f1-score"]),
        "per_class": per_class,
        "best_params": metrics["best_params"],
        "train_real_counts": metrics["train_real_counts"],
        "train_class_counts": metrics["train_class_counts"],
    }

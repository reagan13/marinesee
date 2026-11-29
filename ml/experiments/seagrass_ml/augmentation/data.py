"""Build train-only augmented features. Validation/test are never augmented.

The real-train, validation, and current-curated arrays are reused read-only from
the Phase 2 cache after full binding verification. New copies are featurized
here from train images only.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from ml.src.augment import augment_train
from ml.src.features import extract_vector
from ml.src.preprocess import load_prepared

from . import cache, config, policies
from .bundle import Bundle, Extras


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


def load_train_images(data_root: Path, train_rows: list[dict[str, Any]]) -> list[np.ndarray]:
    from .binding import abs_path

    print(f"load train images: {len(train_rows)} (validation/test not opened)", flush=True)
    return [
        load_prepared(abs_path(data_root, row["rel_path"]), size=config.IMAGE_SIZE)
        for row in train_rows
    ]


def make_extras(
    train_images: list[np.ndarray],
    plan: list[policies.Copy],
    condition_id: str,
) -> Extras:
    if not plan:
        return Extras(x=np.zeros((0, config.FEATURE_LENGTH), dtype=np.float64))
    images = [policies.augment_copy(train_images[source], kind) for source, kind, _ in plan]
    return Extras(
        labels=[label for _, _, label in plan],
        source=[int(source) for source, _, _ in plan],
        kind=[kind for _, kind, _ in plan],
        x=featurize(images, condition_id),
    )


def verify_current_call(
    train_images: list[np.ndarray], labels: list[str], plan: list[policies.Copy]
) -> dict[str, Any]:
    """Call the shared augmenter exactly and confirm the declared A2 plan matches it."""
    images, out_labels = augment_train(train_images, labels, seed=config.SEED)
    copies = images[len(train_images) :]
    expected = [
        policies.augment_copy(train_images[source], kind) for source, kind, _ in plan
    ]
    same_images = len(copies) == len(expected) and all(
        np.array_equal(left, right) for left, right in zip(copies, expected)
    )
    same_labels = out_labels[len(labels) :] == [label for _, _, label in plan]
    return {
        "called": True,
        "function": "ml.src.augment.augment_train",
        "seed": config.SEED,
        "copies": len(copies),
        "plan_copies": len(plan),
        "images_match_plan": bool(same_images),
        "labels_match_plan": bool(same_labels),
        "pass": bool(same_images and same_labels and out_labels[: len(labels)] == list(labels)),
    }


def _fallback_phase2_arrays(data_root: Path, binding: dict[str, Any]) -> dict[str, Any]:
    """Rebuild real/val/current features from images if the Phase 2 cache is stale."""
    from ml.experiments.seagrass_ml.imbalance.data import build_features

    bundle = build_features(data_root, binding)
    all_extras = np.vstack([bundle.x_train_real, bundle.x_base_extra])
    return {
        "train_rel_paths": np.array(bundle.train_rel_paths, dtype=str),
        "train_labels": np.array(bundle.train_labels, dtype=str),
        "x_train_real": bundle.x_train_real,
        "val_rel_paths": np.array(bundle.val_rel_paths, dtype=str),
        "val_labels": np.array(bundle.val_labels, dtype=str),
        "x_val": bundle.x_val,
        "x_base_extra": bundle.x_base_extra,
        "all_base": all_extras,
        "counts_json": np.array("{}"),
    }


def prepare_features(
    data_root: Path,
    binding: dict[str, Any],
    out_dir: Path,
    *,
    reuse_cache: bool = True,
) -> tuple[Bundle, dict[str, Any]]:
    cache_path = out_dir / "features_cache.npz"
    if reuse_cache and cache_path.is_file():
        bundle = cache.load(cache_path)
        print(f"loaded Phase 3 feature cache {cache_path}", flush=True)
        return bundle, {"source": "phase3_cache", "path": str(cache_path)}

    try:
        source = cache.phase2_arrays(config.PHASE2_CACHE)
        cache_source = "phase2_cache"
    except (FileNotFoundError, RuntimeError) as error:
        print(f"Phase 2 cache unusable ({error}); rebuilding from images", flush=True)
        source = _fallback_phase2_arrays(data_root, binding)
        cache_source = "rebuilt_from_images"

    train_labels = [str(value) for value in source["train_labels"]]
    train_images = load_train_images(data_root, binding["train_rows"])
    all_plans = policies.plans_for_labels(train_labels)

    extras: dict[str, Extras] = {}
    for condition_id, (plan, _info) in all_plans.items():
        if condition_id == config.CONTROL_ID:
            extras[condition_id] = Extras(
                labels=[label for _, _, label in plan],
                source=[int(index) for index, _, _ in plan],
                kind=[kind for _, kind, _ in plan],
                x=np.asarray(source["x_base_extra"]),
            )
        else:
            extras[condition_id] = make_extras(train_images, plan, condition_id)

    current_check = verify_current_call(train_images, train_labels, all_plans[config.CONTROL_ID][0])
    sample = min(25, len(extras[config.CONTROL_ID]))
    sample_match = bool(
        sample
        and np.array_equal(
            extras[config.CONTROL_ID].x[:sample],
            featurize(
                [
                    policies.augment_copy(train_images[index], kind)
                    for index, kind in zip(
                        extras[config.CONTROL_ID].source[:sample],
                        extras[config.CONTROL_ID].kind[:sample],
                    )
                ],
                "a2_cache_sample",
            ),
        )
    )

    counts = {
        "real_by_class": dict(sorted(Counter(train_labels).items())),
        "val_by_class": dict(sorted(Counter(str(v) for v in source["val_labels"]).items())),
        "extra_by_class": {
            cid: dict(sorted(Counter(extra.labels).items())) for cid, extra in extras.items()
        },
        "plan_info": {cid: info.__dict__ for cid, (_plan, info) in all_plans.items()},
    }
    provenance = {
        "feature_source": cache_source,
        "phase2_cache_path": str(config.PHASE2_CACHE),
        "phase3_cache_path": str(cache_path),
        "test_rows_loaded": 0,
        "a2_shared_call": current_check,
        "a2_cached_features_sample_match": sample_match,
    }
    bundle = Bundle(
        feature_version=config.FEATURE_VERSION,
        image_size=config.IMAGE_SIZE,
        manifest_sha256=binding["manifest"]["manifest_sha256"],
        split_fingerprint=binding["manifest"]["split_fingerprint"],
        seed=config.SEED,
        train_rel_paths=[str(v) for v in source["train_rel_paths"]],
        train_labels=train_labels,
        x_train_real=np.asarray(source["x_train_real"]),
        val_rel_paths=[str(v) for v in source["val_rel_paths"]],
        val_labels=[str(v) for v in source["val_labels"]],
        x_val=np.asarray(source["x_val"]),
        extras=extras,
        counts=counts,
        provenance=provenance,
    )
    cache.save(cache_path, bundle)
    return bundle, {"source": "built", "path": str(cache_path), "feature_source": cache_source}

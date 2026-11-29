"""Train-only imbalance treatments. Every function is deterministic (seed 42).

Validation and test rows are never touched: all functions operate on the cached
train arrays only. Sampling duplicates rows (no new pixels); targeted
augmentation builds copies from real train images only.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from ml.src.dataset_contract import TRAINABLE_SPECIES

from . import config
from .data import FeatureBundle
from .config import Condition


@dataclass
class TreatedData:
    x: np.ndarray
    labels: list[str]
    class_weight: Any
    counts_before: dict[str, int]
    counts_after: dict[str, int]
    details: dict[str, Any] = field(default_factory=dict)


def _sorted_counts(labels: list[str]) -> dict[str, int]:
    counter = Counter(labels)
    return {slug: int(counter.get(slug, 0)) for slug in TRAINABLE_SPECIES}


def sqrt_class_weights(counts: dict[str, int]) -> dict[str, Any]:
    """w_c = N / (K * sqrt(n_c)), then divide by mean(w) so the mean is 1.0."""
    classes = [slug for slug in TRAINABLE_SPECIES if counts.get(slug, 0) > 0]
    n_total = sum(int(counts[slug]) for slug in classes)
    k = len(classes)
    raw = {slug: n_total / (k * math.sqrt(counts[slug])) for slug in classes}
    mean = sum(raw.values()) / k
    normalized = {slug: raw[slug] / mean for slug in classes}
    return {
        "formula": "w_c = N / (K * sqrt(n_c)); normalized by mean(w) to mean 1.0",
        "n_total": n_total,
        "k_classes": k,
        "mean_weight": mean,
        "raw": raw,
        "normalized": normalized,
        "class_weight": dict(normalized),
    }


def sample_indices(
    labels: list[str], target: int = config.SAMPLING_TARGET_PER_CLASS, seed: int = config.SEED
) -> tuple[np.ndarray, dict[str, Any]]:
    """Deterministic train-only resampling to exactly `target` rows per class."""
    rng = np.random.default_rng(seed)
    by_class = {slug: [] for slug in TRAINABLE_SPECIES}
    for index, label in enumerate(labels):
        by_class.setdefault(label, []).append(index)
    chosen: list[int] = []
    per_class: dict[str, Any] = {}
    for slug in TRAINABLE_SPECIES:
        indexes = by_class.get(slug, [])
        before = len(indexes)
        if before == 0:
            per_class[slug] = {"before": 0, "after": 0, "undersampled": 0, "duplicated": 0}
            continue
        if before > target:
            pick = np.sort(rng.choice(before, size=target, replace=False))
            selected = [indexes[int(i)] for i in pick]
            undersampled = before - target
            duplicated = 0
        elif before < target:
            extra = target - before
            pick = np.sort(rng.choice(before, size=extra, replace=True))
            selected = list(indexes) + [indexes[int(i)] for i in pick]
            undersampled = 0
            duplicated = extra
        else:
            selected = list(indexes)
            undersampled = 0
            duplicated = 0
        chosen.extend(selected)
        per_class[slug] = {
            "before": before,
            "after": len(selected),
            "undersampled": undersampled,
            "duplicated": duplicated,
        }
    return np.asarray(chosen, dtype=int), {
        "target_per_class": target,
        "per_class": per_class,
        "images_augmented": 0,
        "note": "Duplication only; no augment_rgb call, no new pixels.",
    }


def _base(bundle: FeatureBundle) -> tuple[np.ndarray, list[str]]:
    return bundle.base_augmented()


def treatment_none(bundle: FeatureBundle) -> TreatedData:
    x, labels = _base(bundle)
    before = _sorted_counts(labels)
    return TreatedData(
        x=x,
        labels=labels,
        class_weight=None,
        counts_before=before,
        counts_after=dict(before),
        details={"treatment": "none", "note": "Base augmented train set; no imbalance treatment."},
    )


def treatment_balanced(bundle: FeatureBundle) -> TreatedData:
    x, labels = _base(bundle)
    before = _sorted_counts(labels)
    return TreatedData(
        x=x,
        labels=labels,
        class_weight="balanced",
        counts_before=before,
        counts_after=dict(before),
        details={"treatment": "balanced", "note": "scikit-learn balanced class weights."},
    )


def treatment_sqrt_weights(bundle: FeatureBundle) -> TreatedData:
    x, labels = _base(bundle)
    before = _sorted_counts(labels)
    weights = sqrt_class_weights(before)
    return TreatedData(
        x=x,
        labels=labels,
        class_weight=weights["class_weight"],
        counts_before=before,
        counts_after=dict(before),
        details={"treatment": "sqrt_weights", "weights": weights},
    )


def treatment_sampling(bundle: FeatureBundle) -> TreatedData:
    x, labels = _base(bundle)
    before = _sorted_counts(labels)
    indices, details = sample_indices(list(labels))
    sampled_labels = [labels[int(i)] for i in indices]
    after = _sorted_counts(sampled_labels)
    return TreatedData(
        x=x[indices],
        labels=sampled_labels,
        class_weight=None,
        counts_before=before,
        counts_after=after,
        details={"treatment": "sampling", **details},
    )


def treatment_targeted(bundle: FeatureBundle) -> TreatedData:
    x_base, base_labels = _base(bundle)
    before = _sorted_counts(base_labels)
    x = np.vstack([x_base, bundle.x_target_extra])
    labels = list(base_labels) + list(bundle.target_extra_labels)
    after = _sorted_counts(labels)
    return TreatedData(
        x=x,
        labels=labels,
        class_weight=None,
        counts_before=before,
        counts_after=after,
        details={
            "treatment": "targeted_aug",
            "targeted_classes": list(config.TARGETED_CLASSES),
            "target_per_class": config.TARGETED_PER_CLASS,
            "max_extra_copies_per_photo": config.MAX_EXTRA_COPIES_PER_PHOTO,
            "source": "real train images only (not base augmented copies)",
            "plan": bundle.counts.get("target_plan", {}),
        },
    )


_BUILDERS = {
    "none": treatment_none,
    "balanced": treatment_balanced,
    "sqrt_weights": treatment_sqrt_weights,
    "sampling": treatment_sampling,
    "targeted_aug": treatment_targeted,
}


def build_treatment(condition: Condition, bundle: FeatureBundle) -> TreatedData:
    return _BUILDERS[condition.kind](bundle)

"""Deterministic train-only copy schedulers for the six Phase 3 conditions.

A2/A3/A4/A6 reuse the shared round-robin assignment and dynamic stop from
`ml.src.augment`; A5 uses the declared 2:1 geometric:photometric composition.
Only kind selection and copy targets differ. No image is loaded here.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import numpy as np
from skimage.color import hsv2rgb, rgb2hsv

from ml.src.augment import CURATED_KINDS, augment_stop_count
from ml.src.preprocess import augment_rgb

from . import config

Copy = tuple[int, str, str]


@dataclass(frozen=True)
class PlanInfo:
    stop: int
    requested: dict[str, int]
    achieved: dict[str, int]
    reachable: dict[str, bool]
    budget: int


def _copy_counts(n_photos: int, room: int, max_copies: int = config.MAX_COPIES_PER_PHOTO) -> list[int]:
    """Local replica of the shared private `_copy_counts` round-robin."""
    assigned = [0] * n_photos
    if n_photos == 0 or room <= 0:
        return assigned
    cursor = 0
    made = 0
    while made < room:
        if assigned[cursor] < max_copies:
            assigned[cursor] += 1
            made += 1
        cursor = (cursor + 1) % n_photos
        if made < room and all(value >= max_copies for value in assigned):
            break
    return assigned


def _by_class(labels: list[str]) -> dict[str, list[int]]:
    result: dict[str, list[int]] = {}
    for index, label in enumerate(labels):
        result.setdefault(label, []).append(index)
    return result


def _pick(rng: np.random.Generator, kinds: tuple[str, ...], count: int) -> list[str]:
    picked = sorted(int(k) for k in rng.choice(len(kinds), size=count, replace=False))
    return [kinds[k] for k in picked]


def _build(
    labels: list[str],
    *,
    kinds: tuple[str, ...],
    stop: int,
    seed: int,
    classes: tuple[str, ...] | None = None,
) -> list[Copy]:
    rng = np.random.default_rng(seed)
    plan: list[Copy] = []
    by_class = _by_class(labels)
    selected = sorted(by_class) if classes is None else sorted(classes)
    for label in selected:
        indexes = by_class.get(label, [])
        if not indexes:
            continue
        room = max(0, stop - len(indexes))
        room = min(room, config.MAX_COPIES_PER_PHOTO * len(indexes))
        if room == 0:
            continue
        for index, count in zip(indexes, _copy_counts(len(indexes), room)):
            if count:
                plan.extend((index, kind, label) for kind in _pick(rng, kinds, count))
    return plan


def current_plan(labels: list[str], seed: int = config.SEED) -> tuple[list[Copy], PlanInfo]:
    """A2 copy plan; identical kind selection to `augment_train`."""
    stop = augment_stop_count(dict(Counter(labels)))
    plan = _build(labels, kinds=CURATED_KINDS, stop=stop, seed=seed)
    return plan, _info(labels, plan, stop, stop, stop_ceiling=True)


def family_plan(
    labels: list[str], kinds: tuple[str, ...], seed: int = config.SEED
) -> tuple[list[Copy], PlanInfo]:
    """A3/A4: same assignment and stop, restricted to one declared family."""
    stop = augment_stop_count(dict(Counter(labels)))
    plan = _build(labels, kinds=kinds, stop=stop, seed=seed)
    return plan, _info(labels, plan, stop, stop, stop_ceiling=True)


def combined_plan(labels: list[str], seed: int = config.SEED) -> tuple[list[Copy], PlanInfo]:
    """A5: 3->2G+1P, 2->1G+1P, 1->alternate G/P by source order."""
    stop = augment_stop_count(dict(Counter(labels)))
    rng = np.random.default_rng(seed)
    plan: list[Copy] = []
    ordinal = 0
    for label, indexes in sorted(_by_class(labels).items()):
        room = min(max(0, stop - len(indexes)), config.MAX_COPIES_PER_PHOTO * len(indexes))
        if room == 0:
            continue
        for index, count in zip(indexes, _copy_counts(len(indexes), room)):
            if not count:
                continue
            n_geom, n_photo = _composition(count, ordinal)
            ordinal += 1
            chosen = _pick(rng, config.GEOMETRIC_KINDS, n_geom)
            chosen += _pick(rng, config.PHOTOMETRIC_KINDS, n_photo)
            plan.extend((index, kind, label) for kind in chosen)
    return plan, _info(labels, plan, stop, stop, stop_ceiling=True)


def _composition(count: int, ordinal: int) -> tuple[int, int]:
    if count == 3:
        return 2, 1
    if count == 2:
        return 1, 1
    return (1, 0) if ordinal % 2 == 0 else (0, 1)


def targeted_plan(
    labels: list[str],
    *,
    classes: tuple[str, ...] = config.WEAK_CLASSES,
    target: int = config.TARGET_PER_WEAK_CLASS,
    seed: int = config.SEED,
) -> tuple[list[Copy], PlanInfo]:
    """A6: weak-class-only copies from real images; strong classes stay real."""
    plan = _build(labels, kinds=CURATED_KINDS, stop=target, seed=seed, classes=classes)
    return plan, _info(labels, plan, target, target, stop_ceiling=False, classes=classes)


def _info(
    labels: list[str],
    plan: list[Copy],
    stop: int,
    target: int,
    *,
    stop_ceiling: bool,
    classes: tuple[str, ...] | None = None,
) -> PlanInfo:
    real = Counter(labels)
    achieved = Counter(label for _, _, label in plan)
    scope = sorted(classes) if classes else sorted(real)
    requested: dict[str, int] = {}
    reachable: dict[str, bool] = {}
    for label in scope:
        if stop_ceiling:
            room = min(max(0, stop - real[label]), config.MAX_COPIES_PER_PHOTO * real[label])
        else:
            room = max(0, target - real[label])
        requested[label] = room
        reachable[label] = real[label] + min(room, config.MAX_COPIES_PER_PHOTO * real[label]) >= target
    budget = config.MAX_COPIES_PER_PHOTO * len(labels)
    return PlanInfo(
        stop=stop,
        requested=requested,
        achieved={label: int(achieved[label]) for label in scope},
        reachable=reachable,
        budget=budget,
    )


def brightness(rgb: np.ndarray, factor: float) -> np.ndarray:
    """Local HSV-value scaling; hue and saturation are not modified."""
    hsv = np.array(rgb2hsv(rgb.astype(np.float64) / 255.0), copy=True)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * factor, 0.0, 1.0)
    out = hsv2rgb(hsv)
    return np.clip(np.round(out * 255.0), 0, 255).astype(np.uint8)


def _factor_for_kind(kind: str) -> float:
    return dict(zip(config.PHOTOMETRIC_KINDS, config.PHOTOMETRIC_FACTORS))[kind]


def augment_copy(rgb: np.ndarray, kind: str) -> np.ndarray:
    """Dispatch to the shared primitive or the local brightness implementation."""
    if kind in config.PHOTOMETRIC_KINDS:
        return brightness(rgb, _factor_for_kind(kind))
    return augment_rgb(rgb, kind)


def plans_for_labels(labels: list[str]) -> dict[str, tuple[list[Copy], PlanInfo]]:
    return {
        config.BASELINE_ID: ([], _info(labels, [], 0, 0, stop_ceiling=True)),
        config.CONTROL_ID: current_plan(labels),
        "A3_geometric": family_plan(labels, config.GEOMETRIC_KINDS),
        "A4_photometric": family_plan(labels, config.PHOTOMETRIC_KINDS),
        "A5_combined": combined_plan(labels),
        "A6_targeted": targeted_plan(labels),
    }

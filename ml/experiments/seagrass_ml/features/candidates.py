"""Candidate feature builders for Phase 4.

Only handcrafted features are used. v2/v3 in `ml/src/features.py` remain the
frozen base; v4 appends morphology and the masked-background variant reuses v3.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy.ndimage import convolve, distance_transform_edt
from skimage.color import rgb2gray
from skimage.measure import label, regionprops
from skimage.morphology import skeletonize

from ml.src.features import _MIN_BLOB_PX, _NEIGHBORS, _shape_mask, extract_vector

from . import config

MORPH_LEN = 8


def _mask_and_gray(rgb: np.ndarray) -> tuple[np.ndarray, bool, np.ndarray]:
    gray = (rgb2gray(rgb) * 255.0).astype(np.uint8)
    mask, used_fallback = _shape_mask(rgb, gray)
    return mask, used_fallback, gray


def mask_background(rgb: np.ndarray) -> np.ndarray:
    if rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError(f"expected HxWx3 RGB, got {rgb.shape}")
    mask, _used_fallback, _gray = _mask_and_gray(rgb)
    border = np.concatenate(
        (rgb[0, :, :], rgb[-1, :, :], rgb[:, 0, :], rgb[:, -1, :]), axis=0
    )
    fill = np.median(border, axis=0).astype(np.uint8)
    out = rgb.copy()
    out[~mask] = fill
    return out


def morph_extra(rgb: np.ndarray) -> np.ndarray:
    """Eight morphology numbers appended after the frozen v3 block."""
    out = np.zeros(MORPH_LEN, dtype=np.float64)
    mask, _used_fallback, _gray = _mask_and_gray(rgb)
    side = float(max(mask.shape)) or 1.0
    regions = [r for r in regionprops(label(mask)) if r.area >= _MIN_BLOB_PX]
    if not regions:
        return out

    clean = np.zeros_like(mask, dtype=bool)
    for region in regions:
        clean[tuple(region.coords.T)] = True
    skeleton = skeletonize(clean)
    if not skeleton.any():
        largest = max(regions, key=lambda region: region.area)
        out[6] = float(largest.solidity)
        out[7] = float(largest.extent)
        return np.nan_to_num(out)

    width_map = 2.0 * distance_transform_edt(clean)
    widths = width_map[skeleton]
    mean_width = float(np.mean(widths)) if widths.size else 0.0
    q25, q50, q75 = np.percentile(widths, [25, 50, 75]) if widths.size else (0.0, 0.0, 0.0)
    out[0] = float(np.std(widths) / mean_width) if mean_width > 0.0 else 0.0
    out[1] = float((q75 - q25) / q50) if q50 > 0.0 else 0.0
    out[2] = float(skeleton.sum()) / float(clean.sum()) if clean.sum() else 0.0

    neighbor_count = convolve_neighbors(skeleton)
    junctions = skeleton & (neighbor_count >= 3)
    out[3] = float(junctions.sum()) / float(skeleton.sum()) if skeleton.sum() else 0.0

    endpoints = skeleton & (neighbor_count == 1)
    if endpoints.any() and q50 > 0.0:
        tip_width = float(np.median(width_map[endpoints]))
        out[4] = tip_width / q50
        out[5] = tip_width / side

    largest = max(regions, key=lambda region: region.area)
    out[6] = float(largest.solidity)
    out[7] = float(largest.extent)
    return np.nan_to_num(out)


def convolve_neighbors(skeleton: np.ndarray) -> np.ndarray:
    return convolve(skeleton.astype(np.uint8), _NEIGHBORS, mode="constant", cval=0)


def extract_v4(rgb: np.ndarray) -> np.ndarray:
    base = extract_vector(rgb, "v3")
    extra = morph_extra(rgb)
    return np.concatenate((base, extra)).astype(np.float64)


def extract_masked_v3(rgb: np.ndarray) -> np.ndarray:
    return extract_vector(mask_background(rgb), "v3").astype(np.float64)


def extract_source(rgb: np.ndarray, source: str) -> np.ndarray:
    if source == "v3":
        return extract_vector(rgb, "v3").astype(np.float64)
    if source == "v4_morph":
        return extract_v4(rgb)
    if source == "v3_masked_bg":
        return extract_masked_v3(rgb)
    raise KeyError(source)


def slice_features(features: np.ndarray, indices: tuple[int, ...]) -> np.ndarray:
    if features.ndim != 2:
        raise ValueError(f"expected 2-D features, got {features.shape}")
    return features[:, list(indices)]


def prepare_input(features: np.ndarray, condition: config.FeatureCondition) -> np.ndarray:
    if condition.transform == "slice":
        return slice_features(features, condition.indices)
    return features


def feature_spec(condition: config.FeatureCondition) -> dict[str, Any]:
    spec = config.transformed_feature_spec(condition)
    if condition.source == "v3":
        spec["units"] = 156
    elif condition.source == "v4_morph":
        spec["units"] = 164
    elif condition.source == "v3_masked_bg":
        spec["units"] = 156
    spec["no_learned_representation"] = True
    return spec

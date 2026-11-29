"""Shared image-to-vector contract for training and prototype inference."""

from io import BytesIO

import numpy as np
from PIL import Image, ImageOps
from skimage.feature import local_binary_pattern

MAX_SIDE = 192
COLOR_BINS = (12, 8, 8)
TEXTURE_RADII = (1, 2, 4)
ORIENTATION_BINS = 9
FEATURE_SPEC = {
    "version": "nine-species-v1",
    "preprocessing": "EXIF transpose, RGB, aspect-preserving Lanczos thumbnail",
    "max_side": MAX_SIDE,
    "color": {"space": "Pillow HSV", "bins": list(COLOR_BINS)},
    "texture": {"method": "uniform LBP", "points": 8, "radii": list(TEXTURE_RADII)},
    "edges": {"orientation_bins": ORIENTATION_BINS, "grid": [2, 2], "weighted_by": "magnitude"},
    "dtype": "float64",
    "length": sum(COLOR_BINS) + 10 * len(TEXTURE_RADII) + 4 * ORIENTATION_BINS,
}


def normalize(hist):
    hist = np.asarray(hist, dtype=np.float64)
    total = hist.sum()
    return hist / total if total else hist


def preprocess(data):
    with Image.open(BytesIO(data)) as source:
        rgb = ImageOps.exif_transpose(source).convert("RGB")
    if min(rgb.size) < 16:
        raise ValueError("Image must be at least 16 pixels on each side")
    rgb.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
    if min(rgb.size) <= 2 * max(TEXTURE_RADII):
        raise ValueError("Image aspect ratio leaves too few pixels for texture features")
    return rgb


def edge_features(gray):
    dy, dx = np.gradient(gray.astype(np.float64))
    direction = np.mod(np.arctan2(dy, dx), np.pi)
    magnitude = np.hypot(dx, dy)
    halves = [np.array_split(np.arange(size), 2) for size in gray.shape]
    for ys in halves[0]:
        for xs in halves[1]:
            cell = np.ix_(ys, xs)
            hist, _ = np.histogram(direction[cell], bins=ORIENTATION_BINS, range=(0, np.pi),
                                   weights=magnitude[cell])
            yield normalize(hist)


def extract_features(data):
    rgb = preprocess(data)
    hsv = np.asarray(rgb.convert("HSV"))
    gray = np.asarray(rgb.convert("L"))
    histograms = [normalize(np.histogram(hsv[:, :, channel], bins=bins, range=(0, 256))[0])
                  for channel, bins in enumerate(COLOR_BINS)]
    for radius in TEXTURE_RADII:
        codes = local_binary_pattern(gray, 8, radius, method="uniform")
        interior = codes[radius:-radius, radius:-radius]
        histograms.append(normalize(np.bincount(interior.astype(int).ravel(), minlength=10)))
    vector = np.concatenate([*histograms, *edge_features(gray)])
    if vector.size != FEATURE_SPEC["length"] or not np.isfinite(vector).all():
        raise ValueError("Invalid image feature vector")
    return vector

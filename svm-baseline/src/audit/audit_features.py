import math

import cv2
import numpy as np
from PIL import Image


def resize_longest_side(image, longest=128):
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    height, width = image.shape[:2]
    scale = longest / max(height, width)
    target = (max(3, round(width * scale)), max(3, round(height * scale)))
    resized = Image.fromarray(rgb).resize(target, Image.Resampling.BICUBIC)
    return np.asarray(resized, dtype=np.uint8)


def extract_features(image):
    rgb = resize_longest_side(image)
    height, width = rgb.shape[:2]
    features = np.zeros(448, dtype=np.float64)
    red = rgb[:, :, 0]
    green = rgb[:, :, 1]
    blue = rgb[:, :, 2]
    features[:16] = np.bincount(red.ravel() >> 4, minlength=16)
    features[16:32] = np.bincount(green.ravel() >> 4, minlength=16)
    features[32:48] = np.bincount(blue.ravel() >> 4, minlength=16)
    features[:48] /= width * height
    gray = 0.299 * red + 0.587 * green + 0.114 * blue
    interior = gray[1:-1, 1:-1]
    pattern = np.zeros(interior.shape, dtype=np.uint16)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            neighbor = gray[1 + dy:gray.shape[0] - 1 + dy, 1 + dx:gray.shape[1] - 1 + dx]
            pattern = (pattern << 1) | (neighbor >= interior).astype(np.uint16)
    features[48:304] = np.bincount(pattern.ravel(), minlength=256)
    features[48:304] /= max(1, (width - 2) * (height - 2))
    gx = gray[1:-1, 2:] - gray[1:-1, :-2]
    gy = gray[2:, 1:-1] - gray[:-2, 1:-1]
    angles = np.mod(np.arctan2(gy, gx), math.pi)
    bins = np.minimum((angles * 9 / math.pi).astype(int), 8)
    cell_y = (np.arange(1, height - 1) * 4 // height)[:, None]
    cell_x = (np.arange(1, width - 1) * 4 // width)[None, :]
    cells = 4 * cell_y + cell_x
    magnitudes = np.sqrt(gx * gx + gy * gy)
    np.add.at(features, 304 + (cells * 9 + bins).ravel(), magnitudes.ravel())
    for cell in range(16):
        start = 304 + cell * 9
        block = features[start:start + 9]
        features[start:start + 9] = block / math.sqrt(float(np.dot(block, block)) + 1e-12)
    return features

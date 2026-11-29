import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from opencv_crop_proposals import plant_mask, propose_boxes

RULES = ("largest_component", "proposal_top", "plant_union")
FALLBACK = "full_frame_fallback"


def downscale(image):
    height, width = image.shape[:2]
    scale = min(1.0, 900 / max(height, width))
    if scale == 1.0:
        return image, scale
    return cv2.resize(image, (round(width * scale), round(height * scale)),
                      interpolation=cv2.INTER_AREA), scale


def largest_component(mask):
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    if stats.shape[0] <= 1:
        return None, 0.0
    index = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    x, y, width, height, area = (int(value) for value in stats[index])
    return (x, y, width, height), area / float(mask.size)


def union_component(mask):
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return None
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    return (x0, y0, x1 - x0, y1 - y0)


def pad_box(box, fraction, width, height):
    x, y, w, h = box
    pad_x, pad_y = int(round(w * fraction)), int(round(h * fraction))
    x0, y0 = max(0, x - pad_x), max(0, y - pad_y)
    x1, y1 = min(width, x + w + pad_x), min(height, y + h + pad_y)
    return (x0, y0, x1 - x0, y1 - y0)


def to_original(box, scale, width, height):
    x, y, w, h = box
    x0, y0 = max(0, round(x / scale)), max(0, round(y / scale))
    x1, y1 = min(width, round((x + w) / scale)), min(height, round((y + h) / scale))
    if x1 <= x0 or y1 <= y0:
        return None
    return (x0, y0, x1 - x0, y1 - y0)


def region_box(image, rule):
    height, width = image.shape[:2]
    full = (0, 0, width, height)
    if rule == "proposal_top":
        proposal = propose_boxes(image)[0]
        area = proposal["width"] * proposal["height"] / (width * height)
        if proposal["method"] == "whole-frame-fallback" or area < 0.02 or area > 0.98:
            return full, True
        return (proposal["x"], proposal["y"], proposal["width"], proposal["height"]), False
    small, scale = downscale(image)
    plant, _, _ = plant_mask(small)
    if rule == "largest_component":
        box, fraction = largest_component(plant)
        if box is None or fraction < 0.01:
            return full, True
        box = pad_box(box, 0.20, small.shape[1], small.shape[0])
    elif rule == "plant_union":
        if float(plant.mean()) < 0.02:
            return full, True
        box = pad_box(union_component(plant), 0.10, small.shape[1], small.shape[0])
    else:
        raise ValueError(f"Unknown rule: {rule}")
    mapped = to_original(box, scale, width, height)
    if mapped is None or mapped[2] * mapped[3] / (width * height) < 0.02:
        return full, True
    return mapped, False


def crop_region(image, box):
    x, y, width, height = box
    return image[y:y + height, x:x + width]

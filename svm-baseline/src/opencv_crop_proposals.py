from __future__ import annotations

import cv2
import numpy as np

MAX_SIDE = 900
MAX_PROPOSALS = 8
DUPLICATE_IOU = 0.85
SCALES = (0.7, 1.0, 1.35)
TILE_FRACTIONS = (0.3, 0.5, 0.7)


def iou(a, b) -> float:
    x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    inter = x * y
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union else 0.0


def component_boxes(mask: np.ndarray, min_area: int):
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    boxes = []
    for index in range(1, stats.shape[0]):
        x, y, w, h, area = (int(v) for v in stats[index])
        if area >= min_area and w >= 12 and h >= 12:
            boxes.append((x, y, w, h, area))
    return sorted(boxes, key=lambda box: -box[4])[:12]


def density_score(green: np.ndarray, edges: np.ndarray, box) -> float:
    x, y, w, h = box
    plant = float(green[y : y + h, x : x + w].mean())
    edge = min(1.0, float(edges[y : y + h, x : x + w].mean()) * 5.0)
    return 0.72 * plant + 0.28 * edge


def plant_mask(small: np.ndarray):
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    blue, green_channel, red = cv2.split(small.astype(np.int16))
    excess_green = 2 * green_channel - red - blue
    plant = (
        ((hsv[:, :, 0] >= 25) & (hsv[:, :, 0] <= 95) & (hsv[:, :, 1] >= 45))
        | ((excess_green > 25) & (hsv[:, :, 1] >= 35))
    ) & (gray > 35)
    plant = cv2.morphologyEx(plant.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    plant = cv2.morphologyEx(plant, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    edges = cv2.Canny(gray, 60, 140)
    edge_zone = cv2.dilate(edges, np.ones((15, 15), np.uint8))
    return plant, edges, cv2.bitwise_and(edge_zone, plant)


def propose_boxes(image: np.ndarray):
    image_h, image_w = image.shape[:2]
    scale = min(1.0, MAX_SIDE / max(image_h, image_w))
    small = cv2.resize(
        image,
        (max(1, round(image_w * scale)), max(1, round(image_h * scale))),
        interpolation=cv2.INTER_AREA,
    )
    height, width = small.shape[:2]
    plant, edges, edge_plant = plant_mask(small)
    min_area = max(250, int(0.0015 * height * width))

    candidates = []
    for mask, method in ((plant, "green-mask-component"), (edge_plant, "edge-component")):
        for x, y, w, h, _ in component_boxes(mask, min_area):
            center_x, center_y = x + w / 2, y + h / 2
            for multiple in SCALES:
                candidate_w, candidate_h = w * multiple, h * multiple
                x0 = max(0, int(round(center_x - candidate_w / 2)))
                y0 = max(0, int(round(center_y - candidate_h / 2)))
                x1 = min(width, int(round(center_x + candidate_w / 2)))
                y1 = min(height, int(round(center_y + candidate_h / 2)))
                box = (x0, y0, x1 - x0, y1 - y0)
                if box[2] < 30 or box[3] < 30 or box[2] * box[3] > 0.8 * width * height:
                    continue
                candidates.append(
                    {
                        "box": box,
                        "method": f"{method}:{multiple}",
                        "score": density_score(plant, edges, box),
                    }
                )

    side_base = min(height, width)
    for fraction in TILE_FRACTIONS:
        side = max(40, int(side_base * fraction))
        step = max(20, int(side * 0.6))
        for y in range(0, height - side + 1, step):
            for x in range(0, width - side + 1, step):
                box = (x, y, side, side)
                score = density_score(plant, edges, box)
                if score >= 0.12:
                    candidates.append(
                        {"box": box, "method": f"multiscale-tile:{fraction}", "score": score}
                    )

    candidates.sort(key=lambda item: -item["score"])
    families = ("green-mask-component", "edge-component", "multiscale-tile")
    grouped = {family: [c for c in candidates if c["method"].startswith(family)] for family in families}
    used_variants = {family: set() for family in families}
    kept = []

    def accept(candidate, enforce_variant):
        family = candidate["method"].split(":")[0]
        variant = candidate["method"].split(":")[1]
        if enforce_variant and variant in used_variants[family]:
            return False
        if any(iou(candidate["box"], other["box"]) >= DUPLICATE_IOU for other in kept):
            return False
        kept.append(candidate)
        used_variants[family].add(variant)
        return True

    while len(kept) < MAX_PROPOSALS:
        added = False
        for family in families:
            for candidate in grouped[family]:
                if accept(candidate, True):
                    added = True
                    break
            if len(kept) >= MAX_PROPOSALS:
                break
        if not added or len(kept) >= MAX_PROPOSALS:
            break
    for candidate in candidates:
        if len(kept) >= MAX_PROPOSALS:
            break
        accept(candidate, False)
    if not kept:
        box = (0, 0, width, height)
        kept.append({"box": box, "method": "whole-frame-fallback", "score": density_score(plant, edges, box)})

    proposals = []
    for candidate in kept:
        x, y, w, h = candidate["box"]
        x0 = max(0, int(round(x / scale)))
        y0 = max(0, int(round(y / scale)))
        x1 = min(image_w, int(round((x + w) / scale)))
        y1 = min(image_h, int(round((y + h) / scale)))
        if x1 <= x0 or y1 <= y0:
            continue
        if x0 < 0 or y0 < 0 or x1 > image_w or y1 > image_h:
            raise ValueError("proposal outside decoded original")
        proposals.append(
            {
                "x": x0,
                "y": y0,
                "width": x1 - x0,
                "height": y1 - y0,
                "method": candidate["method"],
                "score": round(candidate["score"], 4),
            }
        )
    return proposals

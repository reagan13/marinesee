import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from opencv_crop_proposals import MAX_SIDE, density_score, plant_mask, propose_boxes

cv2.setNumThreads(1)


def downscale(image):
    height, width = image.shape[:2]
    scale = min(1.0, MAX_SIDE / max(height, width))
    if scale == 1.0:
        return image, scale
    resized = cv2.resize(image, (max(1, round(width * scale)), max(1, round(height * scale))),
                         interpolation=cv2.INTER_AREA)
    return resized, scale


def largest_component_fraction(mask):
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    if stats.shape[0] <= 1:
        return 0.0
    return float(stats[1:, cv2.CC_STAT_AREA].max()) / float(mask.size)


def image_metrics(image, with_boxes=False):
    small, scale = downscale(image)
    plant, edges, edge_plant = plant_mask(small)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    height, width = small.shape[:2]
    proposals = propose_boxes(image)
    methods = [proposal["method"] for proposal in proposals]
    metrics = {
        "decoded_width": int(image.shape[1]),
        "decoded_height": int(image.shape[0]),
        "analysis_width": int(width),
        "analysis_height": int(height),
        "analysis_scale": round(float(scale), 6),
        "blur_variance": float(cv2.Laplacian(gray, cv2.CV_64F).var()),
        "plant_fraction": float(plant.mean()),
        "edge_plant_fraction": float(edge_plant.mean()),
        "largest_plant_fraction": largest_component_fraction(plant),
        "frame_density_score": float(density_score(plant, edges, (0, 0, width, height))),
        "proposal_count": len(methods),
        "whole_frame_fallback": any(method == "whole-frame-fallback" for method in methods),
        "proposal_methods": ";".join(methods),
    }
    if with_boxes:
        metrics["proposal_boxes"] = [
            (item["x"], item["y"], item["width"], item["height"]) for item in proposals]
    return metrics


def crop_metrics(crop_image, source_metrics, actual_width=None, actual_height=None):
    small, _ = downscale(crop_image)
    plant, _, _ = plant_mask(small)
    crop_area = int((actual_width or crop_image.shape[1]) * (actual_height or crop_image.shape[0]))
    source_area = int(source_metrics["decoded_width"] * source_metrics["decoded_height"])
    plant_fraction = float(plant.mean())
    source_fraction = float(source_metrics["plant_fraction"])
    return {
        "crop_width": int(actual_width or crop_image.shape[1]),
        "crop_height": int(actual_height or crop_image.shape[0]),
        "crop_area_fraction": crop_area / source_area if source_area else 0.0,
        "crop_plant_fraction": plant_fraction,
        "source_plant_fraction": source_fraction,
        "plant_coverage_ratio": plant_fraction / source_fraction if source_fraction > 0 else 0.0,
    }


def box_iou(first, second):
    x = max(0, min(first[0] + first[2], second[0] + second[2]) - max(first[0], second[0]))
    y = max(0, min(first[1] + first[3], second[1] + second[3]) - max(first[1], second[1]))
    intersection = x * y
    union = first[2] * first[3] + second[2] * second[3] - intersection
    return intersection / union if union else 0.0


def thresholds(train_metrics, train_crops):
    values = lambda key: np.array([row[key] for row in train_metrics], dtype=float)
    crop_values = lambda key: np.array([row[key] for row in train_crops], dtype=float)
    return {
        "blur_p10": float(np.percentile(values("blur_variance"), 10)),
        "largest_plant_p10": float(np.percentile(values("largest_plant_fraction"), 10)),
        "plant_fraction_p10": float(np.percentile(values("plant_fraction"), 10)),
        "density_p10": float(np.percentile(values("frame_density_score"), 10)),
        "crop_plant_p10": float(np.percentile(crop_values("crop_plant_fraction"), 10)),
        "crop_area_p05": float(np.percentile(crop_values("crop_area_fraction"), 5)),
        "crop_area_p95": float(np.percentile(crop_values("crop_area_fraction"), 95)),
        "crop_iou_p10": float(np.percentile(crop_values("proposal_iou"), 10)),
        "crop_coverage_p10": float(np.percentile(crop_values("plant_coverage_ratio"), 10)),
    }


def flag_original(row, limits):
    flags = []
    if row["blur_variance"] <= limits["blur_p10"]:
        flags.append("likely_blur")
    if row["largest_plant_fraction"] <= limits["largest_plant_p10"]:
        flags.append("small_foreground")
    if row["plant_fraction"] <= limits["plant_fraction_p10"]:
        flags.append("background_heavy")
    if row["frame_density_score"] <= limits["density_p10"]:
        flags.append("low_plant_density")
    if row["whole_frame_fallback"]:
        flags.append("whole_frame_proposal_fallback")
    return flags


def flag_crop(row, limits):
    flags = []
    if row["crop_area_fraction"] <= limits["crop_area_p05"]:
        flags.append("very_small_crop")
    if row["crop_area_fraction"] >= limits["crop_area_p95"]:
        flags.append("near_full_frame_crop")
    if row["crop_plant_fraction"] <= limits["crop_plant_p10"]:
        flags.append("background_heavy_crop")
    if row["proposal_iou"] <= limits["crop_iou_p10"]:
        flags.append("crop_off_proposal")
    if row["plant_coverage_ratio"] <= limits["crop_coverage_p10"]:
        flags.append("low_plant_coverage_crop")
    return flags

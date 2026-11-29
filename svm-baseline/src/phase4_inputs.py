"""Validate and load the frozen Version 2 feature contract."""

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

LABELS = (
    "Cymodocea rotundata", "Cymodocea serrulata", "Enhalus acoroides",
    "Halodule pinifolia", "Halodule uninervis", "Halophila minor",
    "Halophila ovalis", "Syringodium isoetifolium", "Thalassia hemprichii",
)
FEATURE_COUNT = 448
TRAINING_SETS = ("originals", "originals_plus_crops")
TRAIN_ORIGINAL = ("train", "original")
TRAIN_CROP = ("train", "crop")
VALIDATION = ("validation", "original")
EXPECTED_COUNTS = {TRAIN_ORIGINAL: 2035, TRAIN_CROP: 9805, VALIDATION: 382}
EXTRACTOR = {
    "implementation": "ImageFeatures.cs",
    "dimensions": FEATURE_COUNT,
    "input": "Full photo or approved training crop; full photos for validation and test",
    "resize": "System.Drawing HighQualityBicubic over gray; longest side 128; "
              "round to nearest even and clamp each side to at least 3",
    "grayscale": "0.299 R + 0.587 G + 0.114 B",
    "blocks": [
        {"start": 0, "length": 48, "description": "16 bins per RGB channel in RGB order; "
         "bin by high nibble and divide by pixel count"},
        {"start": 48, "length": 256, "description": "3x3 LBP excluding border pixels; "
         "neighbors scanned row-major, >= center sets the bit; normalize by interior pixel count"},
        {"start": 304, "length": 144, "description": "4x4 spatial cells in row-major order; "
         "9 unsigned orientation bins per cell from centered gradients excluding borders; "
         "sum gradient magnitudes and divide by sqrt(sum of bin squares + 1e-12) per cell"},
    ],
}


@dataclass
class Samples:
    keys: tuple
    features: np.ndarray
    labels: np.ndarray


@dataclass
class Features:
    training: dict
    validation: Samples
    input_hashes: dict
    counts: dict


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_features(feature_path, split_path, hold_path=None, *, originals_only=False):
    split_bytes = Path(split_path).read_bytes()
    hold_bytes = Path(hold_path).read_bytes() if hold_path is not None else b"[]"
    photos = json.loads(split_bytes)["photos"]
    hold_records = json.loads(hold_bytes)
    assignments = {photo["path"]: photo for photo in photos}
    holds = {record["path"] for record in hold_records}
    if len(assignments) != len(photos) or len(holds) != len(hold_records):
        raise ValueError("Split or hold contains duplicate paths")
    if any(assignments.get(path, {}).get("split") != "train" for path in holds):
        raise ValueError("Every held path must be assigned to training in the split")
    eligible = {path: photo for path, photo in assignments.items()
                if photo["split"] == "train" and path not in holds}
    validation = {path: photo for path, photo in assignments.items()
                  if photo["split"] == "validation"}
    if not originals_only and (len(eligible), len(validation), sum(p["split"] == "test" for p in photos)) != (2035, 382, 471):
        raise ValueError("Split and hold do not match the frozen Phase 4 counts")
    if any(photo["split"] not in ("train", "validation", "test") for photo in photos):
        raise ValueError("Split contains an unknown assignment")
    groups = {}
    for photo in photos:
        group, split = photo["group"], photo["split"]
        if (group is not None or not originals_only) and groups.setdefault(group, split) != split:
            raise ValueError(f"Observation group crosses splits: {group}")

    expected_counts = {TRAIN_ORIGINAL: len(eligible), VALIDATION: len(validation)} if originals_only else EXPECTED_COUNTS
    buckets = {bucket: {} for bucket in expected_counts}
    feature_hash = hashlib.sha256()
    with Path(feature_path).open("rb") as stream:
        for number, line in enumerate(stream, 1):
            feature_hash.update(line)
            try:
                row = json.loads(line)
                _add_row(row, buckets, eligible, validation, use_source_paths=originals_only)
            except (ValueError, TypeError, KeyError, OverflowError) as exc:
                raise ValueError(f"Feature line {number}: {exc}") from exc
    counts = {bucket: len(rows) for bucket, rows in buckets.items()}
    if counts != expected_counts:
        raise ValueError(f"Expected feature rows by kind {expected_counts}; found {counts}")
    if buckets[TRAIN_ORIGINAL].keys() != eligible.keys() or buckets[VALIDATION].keys() != validation.keys():
        raise ValueError("Original rows must exactly cover eligible training and full validation photos")

    originals = _samples(buckets[TRAIN_ORIGINAL])
    full_validation = _samples(buckets[VALIDATION])
    training = {TRAINING_SETS[0]: originals}
    if not originals_only:
        crops = _samples(buckets[TRAIN_CROP])
        training[TRAINING_SETS[1]] = Samples(
            originals.keys + crops.keys,
            np.concatenate((originals.features, crops.features)),
            np.concatenate((originals.labels, crops.labels)),
        )
    return Features(training, full_validation, {
        "feature_file": feature_hash.hexdigest(),
        "split": hashlib.sha256(split_bytes).hexdigest(),
        "training_hold": hashlib.sha256(hold_bytes).hexdigest(),
    }, {
        "total": sum(counts.values()),
        "training_originals": counts[TRAIN_ORIGINAL],
        "training_crops": counts.get(TRAIN_CROP, 0),
        "validation_originals": counts[VALIDATION],
        "test_rows": 0,
    })


def _add_row(row, buckets, eligible, validation, *, use_source_paths=False):
    if not isinstance(row, dict):
        raise ValueError("Expected a JSON object")
    bucket = row["split"], row["kind"]
    if row["split"] == "test":
        raise ValueError("Test rows are forbidden in Phase 4")
    if bucket not in buckets:
        raise ValueError(f"Unexpected split/kind: {bucket}")
    path, source = row["path"], row["source"]
    if not all(isinstance(key, str) and key.strip() for key in (path, source)):
        raise ValueError("Image path and source must be nonempty strings")
    if path in buckets[bucket]:
        raise ValueError(f"Duplicate image key in {bucket}: {path}")
    if bucket == TRAIN_CROP:
        original = eligible.get(source)
    else:
        original = (validation if bucket == VALIDATION else eligible).get(path)
        expected_source = original.get("source", path) if use_source_paths and original else path
        if source != expected_source:
            raise ValueError(f"Incorrect original source: {path}")
    species = row["species"]
    if (original is None or species not in LABELS or original["species"] != species
            or original["group"] != row["group"]):
        raise ValueError(f"Incorrect {row['kind']} provenance: {path}")
    vector = row["features"]
    if not isinstance(vector, list) or len(vector) != FEATURE_COUNT:
        raise ValueError(f"Expected {FEATURE_COUNT} features: {path}")
    if any(type(value) not in (int, float) or not math.isfinite(value) for value in vector):
        raise ValueError(f"Features must be finite numeric values: {path}")
    buckets[bucket][path] = species, np.asarray(vector, dtype=np.float64)


def _samples(rows):
    keys = tuple(sorted(rows))
    labels, vectors = zip(*(rows[key] for key in keys))
    if set(labels) != set(LABELS):
        raise ValueError(f"Missing species: {sorted(set(LABELS) - set(labels))}")
    return Samples(keys, np.stack(vectors), np.asarray(labels))

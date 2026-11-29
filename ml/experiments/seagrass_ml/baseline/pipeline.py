"""Phase 1 training pipeline helpers (data, features, tuning, evaluation).

These are unchanged re-hostings of the original run_baseline.py helpers; they
call shared ml/src functions only. No model or split behavior is altered.
"""

from __future__ import annotations

import numpy as np
from tqdm import tqdm

from ml.src.dataset_contract import IMAGE_SIZE, SPLIT_SEED
from ml.src.features import extract_vector
from ml.src.preprocess import load_prepared
from ml.src.tune_svm import search


def featurize(images: list[np.ndarray], tag: str, version: str) -> np.ndarray:
    rows = [
        extract_vector(image, version=version)
        for image in tqdm(images, desc=f"Features {tag} {version}", unit="img")
    ]
    return np.stack(rows, axis=0)


def load_many(paths, labels, tag: str) -> tuple[list[np.ndarray], list[str], int]:
    images: list[np.ndarray] = []
    keep: list[str] = []
    failed = 0
    for path, label in tqdm(list(zip(paths, labels)), desc=f"Load {tag}", unit="img"):
        try:
            images.append(load_prepared(path, size=IMAGE_SIZE))
        except (OSError, ValueError):
            failed += 1
            continue
        keep.append(label)
    return images, keep, failed


def tune(x_train, y_train, x_val, y_val, version: str) -> list[dict]:
    return search(
        x_train,
        y_train,
        x_val,
        y_val,
        seed=SPLIT_SEED,
        progress=lambda params: tqdm(list(params), desc=f"Tune {version}", unit="model"),
    )


def top_calls(model, features: np.ndarray, labels: list[str]) -> tuple[np.ndarray, np.ndarray]:
    proba = model.predict_proba(features)
    classes = [str(name) for name in model.classes_]
    top = proba.argmax(axis=1)
    confidence = proba[np.arange(len(features)), top]
    correct = np.array([classes[int(col)] == truth for col, truth in zip(top, labels)])
    return confidence, correct

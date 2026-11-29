"""In-memory Phase 3 feature bundle (train + validation only; never test)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from . import config


@dataclass
class Extras:
    labels: list[str] = field(default_factory=list)
    source: list[int] = field(default_factory=list)
    kind: list[str] = field(default_factory=list)
    x: np.ndarray = field(
        default_factory=lambda: np.zeros((0, config.FEATURE_LENGTH), dtype=np.float64)
    )

    def __len__(self) -> int:
        return len(self.labels)


@dataclass
class Bundle:
    feature_version: str
    image_size: int
    manifest_sha256: str
    split_fingerprint: str
    seed: int
    train_rel_paths: list[str]
    train_labels: list[str]
    x_train_real: np.ndarray
    val_rel_paths: list[str]
    val_labels: list[str]
    x_val: np.ndarray
    extras: dict[str, Extras]
    counts: dict[str, Any] = field(default_factory=dict)
    provenance: dict[str, Any] = field(default_factory=dict)

    def train_arrays(self, condition_id: str) -> tuple[np.ndarray, list[str]]:
        extra = self.extras[condition_id]
        x = np.vstack([self.x_train_real, extra.x])
        labels = list(self.train_labels) + list(extra.labels)
        return x, labels

"""Load approved candidate evidence without touching the test split."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from ml.experiments.seagrass_ml.svm.data import Bundle, load_bundle

from . import config

FORBIDDEN_RECORD_KEYS = {"test_metrics", "test_accuracy", "test_macro_f1"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def load_validation_bundle() -> Bundle:
    return load_bundle(config.DEFAULT_MANIFEST, config.PHASE4_CACHE)


@dataclass
class CandidateEvidence:
    definition: config.ApprovedCandidate
    record: dict[str, Any]
    model: Any
    metrics: dict[str, Any]
    confusion: dict[str, Any]
    model_sha256: str
    record_sha256: str
    runtime: dict[str, Any]
    flags: list[str]


def _check_test_lock(record: dict[str, Any]) -> list[str]:
    flags: list[str] = []
    for key in FORBIDDEN_RECORD_KEYS:
        if key in record:
            flags.append(f"record contains forbidden test field: {key}")
    test_access = record.get("test_access", {})
    if test_access.get("accessed") is not False:
        flags.append("record test_access.accessed is not false")
    counts = record.get("counts", {})
    loaded = counts.get("test_rows_loaded", counts.get("test_loaded", 0))
    if int(loaded) != 0:
        flags.append(f"record reports {loaded} loaded test rows")
    return flags


def _check_comparable(record: dict[str, Any]) -> list[str]:
    flags: list[str] = []
    if record.get("manifest_sha256") != config.EXPECTED_MANIFEST_SHA256:
        flags.append("manifest hash mismatch")
    if record.get("split_fingerprint") != config.EXPECTED_SPLIT_FINGERPRINT:
        flags.append("split fingerprint mismatch")
    if int(record.get("feature_length", -1)) != config.FEATURE_LENGTH:
        flags.append("feature length mismatch")
    if int(record.get("seed", -1)) != config.SEED:
        flags.append("seed mismatch")
    metrics = record.get("validation_metrics", {})
    labels = metrics.get("labels")
    if labels is not None and tuple(labels) != config.EXPECTED_LABELS:
        flags.append("validation labels mismatch")
    return flags


def _check_artifacts(item: config.ApprovedCandidate) -> list[str]:
    flags: list[str] = []
    for path in (item.record_path, item.model_path):
        if not path.is_file():
            flags.append(f"missing artifact: {path}")
    return flags


def load_candidate(item: config.ApprovedCandidate) -> CandidateEvidence:
    flags = _check_artifacts(item)
    record = read_json(item.record_path)
    flags.extend(_check_test_lock(record))
    flags.extend(_check_comparable(record))
    model = joblib.load(item.model_path)
    return CandidateEvidence(
        definition=item,
        record=record,
        model=model,
        metrics={},
        confusion={},
        model_sha256=sha256_file(item.model_path),
        record_sha256=sha256_file(item.record_path),
        runtime={},
        flags=flags,
    )

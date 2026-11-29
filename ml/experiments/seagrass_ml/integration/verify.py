"""Validate the packaged v3 artifact without touching the test split."""

from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

import ml.src.identify as identify
import ml.src.serve_identify as serve
from ml.experiments.seagrass_ml.evaluation.data import read_json, sha256_file
from ml.src.features import extract_vector

from . import config


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def baseline_hashes() -> dict[str, str]:
    hashes: dict[str, str] = {}
    for base in config.BASELINE_DIRS:
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file():
                hashes[str(path.relative_to(config.ROOT))] = _sha(path)
    return hashes


def baseline_unchanged(expected: dict[str, str]) -> bool:
    current = baseline_hashes()
    return current == expected


def _jpeg(rgb: np.ndarray) -> bytes:
    buffer = io.BytesIO()
    Image.fromarray(rgb).save(buffer, format="JPEG", quality=92)
    return buffer.getvalue()


def _sample_image() -> np.ndarray:
    rng = np.random.default_rng(config.SEED)
    image = rng.integers(0, 256, size=(320, 320, 3), dtype=np.uint8)
    return image


def _check(rows: list[dict[str, Any]], name: str, passed: bool, detail: Any) -> None:
    rows.append({"check": name, "pass": bool(passed), "detail": detail})


def _clean_process_load() -> dict[str, Any]:
    code = (
        "import json, joblib\n"
        f"m = joblib.load({str(config.MODEL_PATH)!r})\n"
        "print(json.dumps({'n_features_in': int(m.n_features_in_), "
        "'classes': [str(c) for c in m.classes_]}))\n"
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = str(config.ROOT)
    with tempfile.TemporaryDirectory() as temp:
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=temp,
            env=env,
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
        )
    return json.loads(result.stdout.strip().splitlines()[-1])


def verify(artifact: dict[str, Any], expected_baseline: dict[str, str]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    artifact_dir = config.ARTIFACT_DIR
    manifest = read_json(artifact_dir / "artifact_manifest.json")
    metric_doc = read_json(artifact_dir / "metrics.json")
    spec = read_json(artifact_dir / "feature_spec.json")
    label_map = read_json(artifact_dir / "label_map.json")
    frozen = read_json(config.FROZEN_CONFIG)

    _check(rows, "artifact_files_present", all(
        (artifact_dir / name).is_file()
        for name in ("svm_seagrass_v3.joblib", "feature_spec.json", "label_map.json", "threshold.json", "metrics.json", "provenance.json")
    ), sorted(path.name for path in artifact_dir.iterdir()))
    _check(rows, "artifact_manifest_hashes", all(
        sha256_file(artifact_dir / name) == item["sha256"]
        for name, item in manifest["files"].items()
    ), manifest["files"])
    _check(rows, "source_freeze_matches", manifest["source_freeze_sha256"] == frozen["freeze_sha256"], frozen["freeze_sha256"])
    _check(rows, "model_bytes_exact", sha256_file(config.MODEL_PATH) == frozen["artifacts"]["model"]["sha256"], sha256_file(config.MODEL_PATH))
    _check(rows, "feature_spec_exact", sha256_file(artifact_dir / "feature_spec.json") == frozen["artifacts"]["feature_spec"]["sha256"], spec.get("version"))
    _check(rows, "label_map_exact", sha256_file(artifact_dir / "label_map.json") == frozen["artifacts"]["label_map"]["sha256"], label_map)
    _check(rows, "feature_length", int(spec["length"]) == config.FEATURE_LENGTH, spec["length"])

    clean = _clean_process_load()
    _check(rows, "clean_process_load", clean["n_features_in"] == config.FEATURE_LENGTH, clean["n_features_in"])
    _check(rows, "classes_match", tuple(clean["classes"]) == config.EXPECTED_LABELS, clean["classes"])

    model = identify.load_model(config.MODEL_PATH)
    vector = extract_vector(_sample_image(), version=config.FEATURE_VERSION)
    _check(rows, "feature_vector_length", vector.shape == (config.FEATURE_LENGTH,), vector.shape)
    _check(rows, "model_input_length", int(model.n_features_in_) == config.FEATURE_LENGTH, int(model.n_features_in_))
    proba = model.predict_proba(vector.reshape(1, -1))[0]
    _check(rows, "probability_sum", abs(float(proba.sum()) - 1.0) < 1e-6, float(proba.sum()))

    body = _jpeg(_sample_image())
    status, payload = serve.identify_payload(body)
    data = payload.get("data", {})
    _check(rows, "api_identify_status", status == 200, status)
    _check(rows, "api_success_keys", set(payload) == {"success", "data"} and payload["success"] is True, sorted(payload))
    _check(rows, "api_data_keys", set(data) == {"slug", "confidence", "low_confidence", "top"}, sorted(data))
    _check(rows, "api_slug", data.get("slug") in config.EXPECTED_LABELS, data.get("slug"))
    _check(rows, "api_confidence", isinstance(data.get("confidence"), float) and 0.0 <= data["confidence"] <= 1.0, data.get("confidence"))
    _check(rows, "api_low_confidence", isinstance(data.get("low_confidence"), bool), data.get("low_confidence"))
    _check(rows, "api_top3", isinstance(data.get("top"), list) and len(data["top"]) == 3, data.get("top"))
    _check(rows, "api_threshold", metric_doc["retake_threshold"] == 0.44, metric_doc["retake_threshold"])
    _check(rows, "health_default_v2", serve.model_label() == "svm_v2", serve.model_label())

    _check(rows, "error_empty", serve.identify_payload(b"")[0] == 400, "empty body")
    _check(rows, "error_oversize", serve.identify_payload(b"x" * (serve.MAX_BYTES + 1))[0] == 413, "oversize body")
    _check(rows, "error_unreadable", serve.identify_payload(b"not a jpeg")[0] == 400, "invalid image")

    dart = (config.ROOT / "app" / "lib" / "classify" / "api_classifier.dart").read_text(encoding="utf-8")
    _check(rows, "app_parser_contract", all(
        token in dart for token in ("'success'", "'data'", "'slug'", "'confidence'", "'low_confidence'")
    ), "api_classifier.dart")
    _check(rows, "baseline_artifacts_unchanged", baseline_unchanged(expected_baseline), "v1/v2 hashes")
    access = read_json(config.TEST_ACCESS)
    _check(rows, "official_test_not_rerun", access.get("runs_completed") == 1, access.get("runs_completed"))

    serve._MODEL = None
    identify._ACTIVE.update(identify.sidecar(identify.default_model_path()))

    document = {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "all_pass": all(row["pass"] for row in rows),
        "checks": rows,
    }
    (artifact_dir / "checks.json").write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return document


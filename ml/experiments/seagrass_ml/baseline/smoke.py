"""Smoke evidence: load the candidate SVM and score one validation image.

Pass means load/feature/score integrity and a valid class label. It does NOT
assert that a single image is classified correctly; val accuracy is ~0.54.
Test images are never used here.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np

from ml.experiments.seagrass_ml.common.hashing import read_json, sha256_file, write_json
from ml.src.dataset_contract import IMAGE_SIZE
from ml.src.features import extract_vector
from ml.src.preprocess import load_prepared

TOP_K = 3


def run_smoke(out_dir: Path, data_root: Path) -> dict:
    out_dir = out_dir.resolve()
    data_root = data_root.resolve()
    model_path = out_dir / "svm_seagrass_phase01.joblib"
    manifest = read_json(out_dir / "split_manifest.json")
    feature_version = str(read_json(out_dir / "feature_spec.json").get("version", "v3"))
    label_map = read_json(out_dir / "label_map.json")
    valid_slugs = set(label_map.values())

    rows = [f for f in manifest["files"] if f["split"] == "val" and f["decision"] == "selected"]
    if not rows:
        raise RuntimeError("no validation rows in manifest")
    row = rows[0]
    rel_path = row["rel_path"]
    expected = row["label_slug"]

    model = joblib.load(model_path)
    rgb = load_prepared(data_root / rel_path, size=IMAGE_SIZE)
    vector = np.asarray(extract_vector(rgb, version=feature_version))
    proba = np.asarray(model.predict_proba(vector.reshape(1, -1)))[0]
    classes = [str(c) for c in model.classes_]
    order = np.argsort(proba)[::-1][:TOP_K]
    top = [
        {
            "rank": int(rank),
            "slug": classes[int(idx)],
            "confidence": float(proba[int(idx)]),
        }
        for rank, idx in enumerate(order, start=1)
    ]
    predicted = top[0]["slug"]

    checks = {
        "model_loaded": model is not None,
        "feature_length_matches_spec": len(vector) == int(read_json(out_dir / "feature_spec.json")["length"]),
        "probabilities_finite": bool(np.isfinite(proba).all()),
        "probabilities_sum_to_one": bool(abs(float(proba.sum()) - 1.0) < 1e-6),
        "predicted_slug_valid": predicted in valid_slugs,
        "split_is_validation": row["split"] == "val",
    }
    return {
        "kind": "smoke_test",
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "model_path": str(model_path),
        "model_sha256": sha256_file(model_path),
        "image_rel_path": rel_path,
        "split": row["split"],
        "expected_slug": expected,
        "predicted_slug": predicted,
        "confidence": float(proba[int(order[0])]),
        "top_k": top,
        "feature_version": feature_version,
        "feature_length": len(vector),
        "prediction_matches_expected": predicted == expected,
        "checks": checks,
        "pass": all(checks.values()),
        "note": "Pass is load/score integrity on a validation image; test split never used. Single-image disagreement is expected at val accuracy ~0.54.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 1 candidate model smoke test (validation only).")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--data-root", type=Path, default=Path(__file__).resolve().parents[4] / "assets/species/Seagrass")
    args = parser.parse_args()
    report = run_smoke(args.out_dir, args.data_root)
    write_json(args.out_dir / "smoke_test.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

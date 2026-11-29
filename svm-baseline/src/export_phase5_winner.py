"""Export the selected Phase 4 winner and verify it against saved validation predictions."""

from __future__ import annotations

import json
import platform
import shutil
import sys
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[2]
V2 = ROOT / "version-2"
sys.path.insert(0, str(V2 / "src"))

from phase4_artifacts import read_candidate
from phase4_inputs import LABELS, TRAINING_SETS, load_features, sha256
from phase4_runner import CANDIDATES, GRID, _fingerprint, _rank

PHASE4 = V2 / "data/processed/phase-4"
PHASE5 = V2 / "data/processed/phase-5"
WINNER = PHASE5 / "winner"
FEATURE_FILE = V2 / "data/processed/phase-3/crop-features.jsonl"
SPLIT_FILE = V2 / "data/phase-2/split.json"
HOLD_FILE = V2 / "data/phase-3/training-holds.json"


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def current_versions():
    return {
        "python": platform.python_version(),
        **{name: version(name) for name in ("scikit-learn", "numpy", "scipy", "joblib", "threadpoolctl")},
    }


def select_winner(config, features):
    signature = _fingerprint(config)
    records = {}
    for name, index in CANDIDATES:
        directory = PHASE4 / "candidates" / name / f"{index:02d}"
        expected = {
            "run_signature": signature,
            "training_set": name,
            "grid_index": index,
            "settings": GRID[index],
            "training_count": len(features.training[name].keys),
            "validation_count": len(features.validation.keys),
            "validation_keys_sha256": config["validation_keys_sha256"],
        }
        record = read_candidate(directory, expected)
        if record is not None:
            records[name, index] = record
    if not records:
        raise ValueError("No verified Phase 4 fits found")
    missing = [list(candidate) for candidate in CANDIDATES if candidate not in records]
    winner_key = min(records, key=lambda key: _rank(records[key]))
    return records, winner_key, missing, signature


def main():
    config = json.loads((PHASE4 / "run.json").read_bytes())
    features = load_features(FEATURE_FILE, SPLIT_FILE, HOLD_FILE)
    if features.input_hashes != config["input_hashes"]:
        raise ValueError("Phase 3 feature/split/hold hashes changed since Phase 4")
    if _fingerprint(features.validation.keys) != config["validation_keys_sha256"]:
        raise ValueError("Validation keys changed since Phase 4")

    records, winner_key, missing, signature = select_winner(config, features)
    record = records[winner_key]
    source_pipeline = PHASE4 / "candidates" / winner_key[0] / f"{winner_key[1]:02d}" / "pipeline.joblib"
    source_extractor = V2 / "src/ImageFeatures.cs"
    if sha256(source_pipeline) != record["pipeline_sha256"]:
        raise ValueError("Winning source pipeline hash does not match its result")
    if sha256(source_extractor) != config["feature_extractor"]["sha256"]:
        raise ValueError("Extractor source hash does not match Phase 4 run")

    WINNER.mkdir(parents=True, exist_ok=True)
    extractor_dir = WINNER / "extractor"
    extractor_dir.mkdir(parents=True, exist_ok=True)
    pipeline_path = WINNER / "pipeline.joblib"
    extractor_path = extractor_dir / "ImageFeatures.cs"
    shutil.copy2(source_pipeline, pipeline_path)
    shutil.copy2(source_extractor, extractor_path)
    if sha256(pipeline_path) != record["pipeline_sha256"]:
        raise ValueError("Exported pipeline hash changed during copy")
    if sha256(extractor_path) != config["feature_extractor"]["sha256"]:
        raise ValueError("Exported extractor hash changed during copy")

    pipeline = joblib.load(pipeline_path)
    steps = {}
    for name, estimator in pipeline.named_steps.items():
        steps[name] = {"class": type(estimator).__name__, "params": estimator.get_params()}
    validation = features.validation
    with threadpool_limits(limits=1):
        predictions = pipeline.predict(validation.features)
    expected = np.asarray(record["validation_predictions"], dtype=object)
    matches = int(np.count_nonzero(predictions == expected))
    if matches != len(expected) or set(predictions.tolist()) - set(LABELS):
        raise ValueError(f"Export reproduced {matches}/{len(expected)} saved validation predictions")

    export = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "selected": {
            "training_set": winner_key[0],
            "grid_index": winner_key[1],
            "settings": record["settings"],
            "selection_rule": "validation macro F1, validation accuracy, originals-only, recorded grid order",
        },
        "phase4": {
            "completed_fits": len(records),
            "expected_fits": len(CANDIDATES),
            "grid_stopped_early": len(records) != len(CANDIDATES),
            "missing_candidates": missing,
            "run_signature": signature,
        },
        "label_order": list(LABELS),
        "feature_count": 448,
        "extractor": {**config["feature_extractor"], "sha256": sha256(extractor_path)},
        "input_hashes": config["input_hashes"],
        "pipeline_sha256": sha256(pipeline_path),
        "pipeline_steps": steps,
        "validation_metrics": record["validation"],
        "versions": {"training": config["versions"], "verification": current_versions()},
        "notes": [
            "Phase 4 versions differ from the current verification environment; saved validation predictions were used as the exact compatibility check.",
            "No retraining or tuning was performed.",
        ],
    }
    verification = {
        "created_at": export["created_at"],
        "validation_count": len(validation.keys),
        "reproduced_predictions": matches,
        "mismatches": len(expected) - matches,
        "validation_keys_sha256": config["validation_keys_sha256"],
        "pipeline_sha256": export["pipeline_sha256"],
        "expected_from": str(source_pipeline.relative_to(ROOT).as_posix()),
    }
    write_json(PHASE5 / "phase4-selection.json", export["phase4"])
    write_json(WINNER / "export.json", export)
    write_json(WINNER / "validation-verification.json", verification)
    print(f"completed_fits={len(records)}/{len(CANDIDATES)} winner={winner_key}")
    print(f"validation_reproduced={matches}/{len(expected)}")
    print(f"export={WINNER.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()

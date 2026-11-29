"""One controlled 156-feature v3 extractor comparison on V2 originals-only grid 17."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[2]
V2 = ROOT / "version-2"
sys.path.insert(0, str(V2 / "src"))
sys.path.insert(0, str(ROOT / "ml"))

from phase4_inputs import LABELS, TRAINING_SETS, load_features
from phase4_runner import GRID
from src.dataset_contract import IMAGE_SIZE
from src.features import extract_vector, feature_spec
from src.preprocess import load_prepared

GRID_INDEX = 17
SETTINGS = GRID[GRID_INDEX]
FEATURE_LENGTH = 156
FROZEN_COMMIT = "4189a49a41b99ce345230cfa720020f7aa4654d8"
SOURCE_FILES = ("ml/src/preprocess.py", "ml/src/leaf_focus.py", "ml/src/features.py")
FEATURE_FILE = V2 / "data/processed/phase-3/crop-features.jsonl"
SPLIT_FILE = V2 / "data/phase-2/split.json"
HOLD_FILE = V2 / "data/phase-3/training-holds.json"
BASELINE_FILE = V2 / "data/processed/phase-4/candidates/originals/17/result.json"
OUT = V2 / "data/processed/v3-extractor-comparison"
CACHE = OUT / "v3-features.npz"
PIPELINE_FILE = OUT / "pipeline.joblib"
COMPARISON_FILE = OUT / "comparison.json"
REPORT_FILE = V2 / "v3-extractor-comparison-report.md"


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()


def write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def git_output(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def verify_extractor_code():
    blobs = {}
    for relative in SOURCE_FILES:
        frozen = git_output("rev-parse", f"{FROZEN_COMMIT}:{relative}")
        current = git_output("hash-object", relative)
        if frozen != current:
            raise ValueError(f"{relative} differs from frozen commit {FROZEN_COMMIT}")
        blobs[relative] = {"frozen": frozen, "current": current}
    spec = feature_spec("v3")
    if spec["length"] != FEATURE_LENGTH:
        raise ValueError(f"v3 feature length is {spec['length']}, expected {FEATURE_LENGTH}")
    if IMAGE_SIZE != 256:
        raise ValueError(f"IMAGE_SIZE is {IMAGE_SIZE}, expected 256")
    return {
        "frozen_commit": FROZEN_COMMIT,
        "python_files": blobs,
        "feature_spec": spec,
        "image_size": IMAGE_SIZE,
        "runtime": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "joblib": joblib.__version__,
            **{name: version(name) for name in ("scikit-learn", "scikit-image", "scipy")},
        },
    }


def verify_inputs(features, baseline):
    originals = features.training[TRAINING_SETS[0]]
    validation = features.validation
    photos = {photo["path"]: photo for photo in json.loads(SPLIT_FILE.read_bytes())["photos"]}
    holds = {record["path"] for record in json.loads(HOLD_FILE.read_bytes())}
    train_keys, val_keys = originals.keys, validation.keys
    if len(train_keys) != 2035 or len(val_keys) != 382:
        raise ValueError(f"Expected 2035/382 originals, found {len(train_keys)}/{len(val_keys)}")
    if set(train_keys) & set(val_keys):
        raise ValueError("Training and validation keys overlap")
    if holds & set(train_keys):
        raise ValueError("Phase 3 hold appears in training")
    for key in train_keys:
        if photos[key]["split"] != "train":
            raise ValueError(f"Training key is not assigned to train: {key}")
    for key in val_keys:
        if photos[key]["split"] != "validation":
            raise ValueError(f"Validation key is not assigned to validation: {key}")
    train_groups = {photos[key]["group"] for key in train_keys}
    val_groups = {photos[key]["group"] for key in val_keys}
    if train_groups & val_groups:
        raise ValueError("Training and validation observation groups overlap")
    validation_hash = fingerprint(val_keys)
    if baseline["training_set"] != "originals" or baseline["grid_index"] != GRID_INDEX:
        raise ValueError("Saved baseline is not originals-only grid 17")
    if baseline["settings"] != SETTINGS:
        raise ValueError(f"Grid 17 settings changed: {SETTINGS}")
    if baseline["training_count"] != len(train_keys) or baseline["validation_count"] != len(val_keys):
        raise ValueError("Saved baseline counts differ from the frozen originals-only set")
    if baseline["validation_keys_sha256"] != validation_hash:
        raise ValueError("Saved baseline validation keys differ from the frozen validation set")
    predictions = np.asarray(baseline["validation_predictions"], dtype=object)
    report = classification_report(validation.labels, predictions, labels=LABELS,
                                   output_dict=True, zero_division=0)
    accuracy = float(accuracy_score(validation.labels, predictions))
    macro_f1 = float(f1_score(validation.labels, predictions, labels=LABELS,
                              average="macro", zero_division=0))
    if not np.isclose(accuracy, baseline["validation"]["accuracy"]):
        raise ValueError("Saved baseline accuracy does not match saved predictions")
    if not np.isclose(macro_f1, baseline["validation"]["macro_f1"]):
        raise ValueError("Saved baseline macro F1 does not match saved predictions")
    for label in LABELS:
        saved = baseline["per_species"][label]["recall"]
        if not np.isclose(report[label]["recall"], saved):
            raise ValueError(f"Saved recall for {label} does not match saved predictions")
    return {
        "training_originals": len(train_keys),
        "validation_originals": len(val_keys),
        "training_groups": len(train_groups),
        "validation_groups": len(val_groups),
        "held_photos": sorted(holds),
        "validation_keys_sha256": validation_hash,
    }


def extract_one(relative_path):
    rgb = load_prepared(ROOT / relative_path, size=IMAGE_SIZE)
    return extract_vector(rgb, version="v3")


def load_or_extract(all_keys):
    expected_shape = (len(all_keys), FEATURE_LENGTH)
    if CACHE.exists():
        cached = np.load(CACHE)
        if list(cached["keys"]) != list(all_keys) or cached["features"].shape != expected_shape:
            raise ValueError("Cached v3 features do not match the frozen originals-only key order")
        return cached["features"].copy(), True, 0.0, min(8, os.cpu_count() or 1)
    missing = [key for key in all_keys if not (ROOT / key).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing {len(missing)} source photos, first: {missing[0]}")
    OUT.mkdir(parents=True, exist_ok=True)
    workers = min(8, os.cpu_count() or 1)
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        vectors = list(pool.map(extract_one, all_keys))
    matrix = np.stack(vectors)
    elapsed = time.perf_counter() - started
    if matrix.shape != expected_shape or not np.isfinite(matrix).all():
        raise ValueError("v3 extraction produced invalid features")
    temporary = CACHE.with_name(CACHE.stem + ".tmp.npz")
    np.savez_compressed(temporary, keys=np.asarray(all_keys, dtype=str), features=matrix)
    temporary.replace(CACHE)
    return matrix, False, elapsed, workers


def metrics_for(labels, predictions):
    report = classification_report(labels, predictions, labels=LABELS,
                                   output_dict=True, zero_division=0)
    return {
        "accuracy": float(accuracy_score(labels, predictions)),
        "macro_f1": float(f1_score(labels, predictions, labels=LABELS,
                                   average="macro", zero_division=0)),
        "per_species": {label: dict(report[label]) for label in LABELS},
    }


def choose_winner(left, right):
    if right["macro_f1"] != left["macro_f1"]:
        return "v3_156" if right["macro_f1"] > left["macro_f1"] else "v2_grid17_448"
    if right["accuracy"] != left["accuracy"]:
        return "v3_156" if right["accuracy"] > left["accuracy"] else "v2_grid17_448"
    return "tie"


def render_report(comparison):
    base = comparison["baseline"]
    challenger = comparison["v3_156"]
    counts = comparison["verification"]
    winner = comparison["winner"]
    lines = [
        "# Controlled 156-feature v3 extractor comparison",
        "",
        "One fit on the frozen V2 originals-only training set; no crops, augmentation, test photos, or full grid.",
        "",
        "## Extractor provenance",
        "",
        f"Exact historical v3 code from `docs/22-project-status-report.md` was reproduced from `ml/src` at frozen commit `{comparison['extractor']['frozen_commit']}`.",
        "",
        "| Source | Git blob |",
        "| --- | --- |",
    ]
    for relative, blobs in comparison["extractor"]["python_files"].items():
        lines.append(f"| `{relative}` | `{blobs['current']}` |")
    lines.extend([
        "",
        f"`feature_spec('v3')` length: {comparison['extractor']['feature_spec']['length']}.",
        f"Input: {comparison['extractor']['feature_spec']['input']}; image size {comparison['extractor']['image_size']}.",
        f"Spec: {comparison['extractor']['feature_spec']['shape']}.",
        "",
        "## Dataset verification",
        "",
        f"- Training originals: {counts['training_originals']:,}; validation originals: {counts['validation_originals']:,}.",
        f"- Validation key SHA-256: `{counts['validation_keys_sha256']}`; matches saved grid 17 result.",
        f"- Observation groups: {counts['training_groups']:,} training, {counts['validation_groups']:,} validation; zero overlap.",
        f"- Phase 3 hold: `{counts['held_photos'][0]}`; absent from training.",
        "- Saved grid 17 predictions were recomputed against validation labels and matched accuracy, macro F1, and every per-species recall.",
        "",
        "## Validation results",
        "",
        f"Grid index {comparison['grid_index']}: {comparison['settings']}.",
        "",
        "| Extractor | Accuracy | Macro F1 |",
        "| --- | ---: | ---: |",
        f"| V2 grid 17 (saved 448-feature result) | {base['accuracy']:.4f} | {base['macro_f1']:.4f} |",
        f"| Historical v3 (156 features, fresh fit) | {challenger['accuracy']:.4f} | {challenger['macro_f1']:.4f} |",
        "",
        "## Per-species validation recall",
        "",
        "| Species | Support | V2 grid 17 recall | v3 recall | Delta |",
        "| --- | ---: | ---: | ---: | ---: |",
    ])
    for label in LABELS:
        old = base["per_species"][label]
        new = challenger["per_species"][label]
        lines.append(f"| {label} | {int(old['support'])} | {old['recall']:.4f} | {new['recall']:.4f} | {new['recall'] - old['recall']:+.4f} |")
    lines.extend([
        "",
        f"Winner by macro F1, then accuracy tie-breaker: **{winner}**.",
        "",
        "## Artifacts",
        "",
        f"- Pipeline: `{comparison['pipeline']}`",
        f"- Config and metrics: `{comparison['comparison_file']}`",
        f"- v3 feature cache: `{comparison['extractor']['cache']}` (reused: {comparison['extractor']['cache_reused']})",
        f"- Extractor workers: {comparison['extractor']['workers']}; extraction seconds: {comparison['extractor']['seconds']:.1f}.",
        "- Existing `crop-features.jsonl`, Phase 4 candidates, checkpoints, and the 471 reserved test photos were not changed.",
        "- No full grid search and no test evaluation were run.",
        "",
    ])
    REPORT_FILE.write_text("\n".join(lines), encoding="utf-8")


def main():
    if SETTINGS != {"kernel": "rbf", "C": 1, "gamma": 0.001, "class_weight": "balanced"}:
        raise ValueError(f"Grid index 17 changed: {SETTINGS}")
    extractor = verify_extractor_code()
    features = load_features(FEATURE_FILE, SPLIT_FILE, HOLD_FILE)
    baseline_raw = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    verification = verify_inputs(features, baseline_raw)
    originals = features.training[TRAINING_SETS[0]]
    validation = features.validation
    all_keys = originals.keys + validation.keys
    n_train = len(originals.keys)
    matrix, cache_reused, seconds, workers = load_or_extract(all_keys)
    extractor.update({
        "cache": CACHE.relative_to(ROOT).as_posix(),
        "cache_reused": cache_reused,
        "seconds": seconds,
        "workers": workers,
        "features_sha256": hashlib.sha256(matrix.tobytes()).hexdigest(),
    })
    svc_parameters = {key: value for key, value in SETTINGS.items()
                      if key != "gamma" or value is not None}
    with threadpool_limits(limits=1):
        pipeline = make_pipeline(StandardScaler(), SVC(**svc_parameters))
        pipeline.fit(matrix[:n_train], originals.labels)
        predictions = pipeline.predict(matrix[n_train:])
    baseline = {
        "accuracy": float(baseline_raw["validation"]["accuracy"]),
        "macro_f1": float(baseline_raw["validation"]["macro_f1"]),
        "per_species": {label: dict(baseline_raw["per_species"][label]) for label in LABELS},
    }
    challenger = metrics_for(validation.labels, predictions)
    comparison = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "grid_index": GRID_INDEX,
        "settings": SETTINGS,
        "verification": verification,
        "baseline_result": BASELINE_FILE.relative_to(ROOT).as_posix(),
        "baseline": baseline,
        "v3_156": challenger,
        "winner": choose_winner(baseline, challenger),
        "extractor": extractor,
        "input_hashes": features.input_hashes,
        "pipeline": PIPELINE_FILE.relative_to(ROOT).as_posix(),
        "comparison_file": COMPARISON_FILE.relative_to(ROOT).as_posix(),
        "notes": [
            "No crops, augmentation, test photos, or full grid search.",
            "Existing features and checkpoints were left intact.",
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, PIPELINE_FILE)
    write_json(COMPARISON_FILE, comparison)
    render_report(comparison)
    print(f"baseline accuracy={baseline['accuracy']:.4f} macro_f1={baseline['macro_f1']:.4f}")
    print(f"v3 accuracy={challenger['accuracy']:.4f} macro_f1={challenger['macro_f1']:.4f}")
    print(f"winner={comparison['winner']}")
    print(f"report={REPORT_FILE.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()

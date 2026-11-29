"""Score the frozen Phase 5 winner once on the held-out test split and report results."""

from __future__ import annotations

import hashlib
import json
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.exceptions import InconsistentVersionWarning
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[2]
V2 = ROOT / "version-2"
PHASE5 = V2 / "data/processed/phase-5"
WINNER = PHASE5 / "winner"
EXPORT_FILE = WINNER / "export.json"
VALIDATION_FILE = WINNER / "validation-verification.json"
PIPELINE_FILE = WINNER / "pipeline.joblib"
EXTRACTOR_FILE = WINNER / "extractor/ImageFeatures.cs"
FEATURE_FILE = PHASE5 / "test-features.jsonl"
FEATURE_MANIFEST = PHASE5 / "test-features-manifest.json"
PREDICTIONS_FILE = PHASE5 / "test-predictions.json"
METRICS_FILE = PHASE5 / "test-metrics.json"
REPORT_FILE = V2 / "phase-5-test-report.md"


def read_json(path):
    return json.loads(Path(path).read_bytes())


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()


def verify_export(export):
    if sha256(PIPELINE_FILE) != export["pipeline_sha256"]:
        raise ValueError("Exported pipeline hash changed")
    if sha256(EXTRACTOR_FILE) != export["extractor"]["sha256"]:
        raise ValueError("Exported extractor hash changed")
    if sha256(V2 / "src/ImageFeatures.cs") != export["extractor"]["sha256"]:
        raise ValueError("Live extractor source differs from the exported extractor")
    verification = read_json(VALIDATION_FILE)
    if verification["reproduced_predictions"] != 382 or verification["mismatches"] != 0:
        raise ValueError("Exported pipeline did not reproduce all 382 validation predictions")
    return verification


def verify_split(export):
    split_bytes = (V2 / "data/phase-2/split.json").read_bytes()
    split_hash = hashlib.sha256(split_bytes).hexdigest()
    if split_hash != export["input_hashes"]["split"]:
        raise ValueError("Phase 2 split hash changed since Phase 4")
    hold_bytes = (V2 / "data/phase-3/training-holds.json").read_bytes()
    hold_hash = hashlib.sha256(hold_bytes).hexdigest()
    if hold_hash != export["input_hashes"]["training_hold"]:
        raise ValueError("Phase 3 hold hash changed since Phase 4")
    if sha256(V2 / "data/processed/phase-3/crop-features.jsonl") != export["input_hashes"]["feature_file"]:
        raise ValueError("Phase 3 feature hash changed since Phase 4")

    photos = json.loads(split_bytes)["photos"]
    holds = {record["path"] for record in json.loads(hold_bytes)}
    test = sorted((photo for photo in photos if photo["split"] == "test"), key=lambda photo: photo["path"])
    train = [photo for photo in photos if photo["split"] == "train" and photo["path"] not in holds]
    validation = [photo for photo in photos if photo["split"] == "validation"]
    if len(test) != 471:
        raise ValueError(f"Expected 471 test photos, found {len(test)}")
    if len({photo["path"] for photo in test}) != len(test):
        raise ValueError("Duplicate test photo keys")
    test_paths = {photo["path"] for photo in test}
    train_paths = {photo["path"] for photo in train}
    validation_paths = {photo["path"] for photo in validation}
    if test_paths & train_paths or test_paths & validation_paths:
        raise ValueError("Test photo keys overlap training or validation")
    test_groups = {photo["group"] for photo in test}
    train_groups = {photo["group"] for photo in train}
    validation_groups = {photo["group"] for photo in validation}
    if test_groups & train_groups or test_groups & validation_groups:
        raise ValueError("Test observation groups overlap training or validation")
    if any(photo["species"] not in export["label_order"] or not photo["group"] for photo in test):
        raise ValueError("Test photo has invalid species or group")
    for photo in test:
        path = ROOT / photo["path"]
        if not path.is_file() or sha256(path) != photo["sha256"]:
            raise ValueError(f"Test photo hash or presence failed: {photo['path']}")
    return {
        "test": test,
        "test_keys_sha256": fingerprint([photo["path"] for photo in test]),
        "split_sha256": split_hash,
        "hold_sha256": hold_hash,
        "training_groups": len(train_groups),
        "validation_groups": len(validation_groups),
        "test_groups": len(test_groups),
        "held_photos": sorted(holds),
    }


def load_feature_rows(test, export):
    manifest = read_json(FEATURE_MANIFEST)
    feature_hash = sha256(FEATURE_FILE)
    if manifest["count"] != 471 or manifest["feature_file_sha256"] != feature_hash:
        raise ValueError("Test feature manifest does not match the feature file")
    if manifest["extractor_sha256"] != export["extractor"]["sha256"]:
        raise ValueError("Test features were not extracted with the exported extractor")
    rows = [json.loads(line) for line in FEATURE_FILE.read_bytes().splitlines()]
    if len(rows) != 471:
        raise ValueError(f"Expected 471 test feature rows, found {len(rows)}")
    expected = {photo["path"]: photo for photo in test}
    seen = set()
    for row in rows:
        path = row["path"]
        photo = expected.get(path)
        if path in seen or photo is None:
            raise ValueError(f"Unexpected or duplicate test feature path: {path}")
        seen.add(path)
        if (row["source"] != path or row["split"] != "test" or row["kind"] != "original"
                or row["species"] != photo["species"] or row["group"] != photo["group"]):
            raise ValueError(f"Test feature provenance mismatch: {path}")
        vector = row["features"]
        if len(vector) != 448 or not all(isinstance(value, (int, float)) and np.isfinite(value) for value in vector):
            raise ValueError(f"Invalid 448-feature vector: {path}")
    return rows, feature_hash


def score_once(rows, export):
    pipeline = joblib.load(PIPELINE_FILE)
    matrix = np.asarray([row["features"] for row in rows], dtype=np.float64)
    with warnings.catch_warnings(), threadpool_limits(limits=1):
        warnings.simplefilter("ignore", category=InconsistentVersionWarning)
        predictions = pipeline.predict(matrix)
    return [
        {
            "path": row["path"],
            "group": row["group"],
            "species": row["species"],
            "prediction": str(prediction),
            "correct": str(prediction) == row["species"],
        }
        for row, prediction in zip(rows, predictions)
    ]


def existing_predictions(export, split_info, feature_hash):
    if not PREDICTIONS_FILE.exists():
        return None
    payload = read_json(PREDICTIONS_FILE)
    checks = {
        "export_sha256": sha256(EXPORT_FILE),
        "pipeline_sha256": export["pipeline_sha256"],
        "split_sha256": split_info["split_sha256"],
        "test_keys_sha256": split_info["test_keys_sha256"],
        "feature_file_sha256": feature_hash,
    }
    if any(payload.get(key) != value for key, value in checks.items()):
        raise ValueError("Existing Phase 5 prediction file does not match this model and split")
    rows = payload["predictions"]
    expected = {photo["path"]: photo for photo in split_info["test"]}
    if len(rows) != 471 or {row["path"] for row in rows} != set(expected):
        raise ValueError("Existing Phase 5 prediction file does not cover the test split")
    for row in rows:
        photo = expected[row["path"]]
        if row["species"] != photo["species"] or row["group"] != photo["group"]:
            raise ValueError(f"Existing prediction provenance mismatch: {row['path']}")
        row["correct"] = row["prediction"] == row["species"]
    return rows


def compute_metrics(rows):
    labels = [row["species"] for row in rows]
    predictions = [row["prediction"] for row in rows]
    report = classification_report(labels, predictions, labels=list(EXPORT["label_order"]),
                                   output_dict=True, zero_division=0)
    accuracy = float(accuracy_score(labels, predictions))
    return {
        "correct": int(sum(row["correct"] for row in rows)),
        "total": len(rows),
        "accuracy": accuracy,
        "macro_f1": float(f1_score(labels, predictions, labels=list(EXPORT["label_order"]),
                                   average="macro", zero_division=0)),
        "target_met": accuracy >= 0.85,
        "per_species": {label: dict(report[label]) for label in EXPORT["label_order"]},
        "confusion_matrix": confusion_matrix(labels, predictions, labels=list(EXPORT["label_order"])).tolist(),
    }


def render_report(metrics, export, split_info, validation, feature_hash, scored_now):
    labels = export["label_order"]
    lines = [
        "# MarineSee Version 2 Phase 5 final test",
        "",
        f"Created: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Model selection and Phase 4 stop",
        "",
        f"Active Phase 4 trainer was stopped. Completed fits: **{export['phase4']['completed_fits']}/{export['phase4']['expected_fits']}**.",
        f"The 64-fit grid was stopped early; missing fits: {export['phase4']['missing_candidates']}.",
        f"Selected `{export['selected']['training_set']}` grid {export['selected']['grid_index']}: {export['selected']['settings']} by {export['selected']['selection_rule']}.",
        f"Validation accuracy {export['validation_metrics']['accuracy']:.4f}; validation macro F1 {export['validation_metrics']['macro_f1']:.4f}.",
        "",
        "## Export verification",
        "",
        f"Reloaded export reproduced **{validation['reproduced_predictions']}/{validation['validation_count']}** saved validation predictions with {validation['mismatches']} mismatches.",
        f"Pipeline SHA-256: `{export['pipeline_sha256']}`.",
        f"Extractor SHA-256: `{export['extractor']['sha256']}`.",
        f"Training versions: `{export['versions']['training']}`; scoring versions: `{export['versions']['verification']}`.",
        "",
        "## Test split and scoring",
        "",
        f"Test photos: {metrics['total']}; keys SHA-256 `{split_info['test_keys_sha256']}`.",
        f"Groups: {split_info['training_groups']} training, {split_info['validation_groups']} validation, {split_info['test_groups']} test; zero overlap.",
        f"Phase 3 hold remains in training: `{split_info['held_photos'][0]}`.",
        f"Test feature file SHA-256: `{feature_hash}`; extracted with the exported 448-feature extractor.",
        f"Scoring mode: {'fresh single pipeline.predict call' if scored_now else 'reused existing verified prediction file'}.",
        "",
        "## Final test results",
        "",
        f"Correct: **{metrics['correct']}/{metrics['total']}**.",
        f"Test accuracy: **{metrics['accuracy']:.4f}** ({metrics['accuracy']:.2%}).",
        f"Test macro F1: **{metrics['macro_f1']:.4f}**.",
        f"Study 85% accuracy target: **{'MET' if metrics['target_met'] else 'NOT MET'}**.",
        "",
        "## Per-species test metrics",
        "",
        "| Species | Precision | Recall | F1 | Support |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for label in labels:
        row = metrics["per_species"][label]
        lines.append(f"| {label} | {row['precision']:.4f} | {row['recall']:.4f} | {row['f1-score']:.4f} | {int(row['support'])} |")
    lines.extend([
        "",
        "## Confusion matrix",
        "",
        "Rows are true species; columns are predicted species.",
        "",
        "| True / Predicted | " + " | ".join(labels) + " |",
        "| --- | " + " | ".join("---:" for _ in labels) + " |",
    ])
    for label, row in zip(labels, metrics["confusion_matrix"]):
        lines.append(f"| {label} | " + " | ".join(str(value) for value in row) + " |")
    lines.extend([
        "",
        "## Reproducibility record",
        "",
        f"- Export: `{EXPORT_FILE.relative_to(ROOT).as_posix()}` (SHA-256 `{sha256(EXPORT_FILE)}`).",
        f"- Pipeline: `{PIPELINE_FILE.relative_to(ROOT).as_posix()}`.",
        f"- Exported extractor: `{EXTRACTOR_FILE.relative_to(ROOT).as_posix()}`.",
        f"- Split SHA-256: `{split_info['split_sha256']}`; hold SHA-256: `{split_info['hold_sha256']}`.",
        f"- Phase 3 features SHA-256: `{export['input_hashes']['feature_file']}`.",
        f"- Per-photo predictions: `{PREDICTIONS_FILE.relative_to(ROOT).as_posix()}`.",
        f"- Metrics JSON: `{METRICS_FILE.relative_to(ROOT).as_posix()}`.",
        "- No retraining, tuning, preprocessing changes, alternate candidates, or test-based model changes were performed.",
        "",
    ])
    REPORT_FILE.write_text("\n".join(lines), encoding="utf-8")


EXPORT = read_json(EXPORT_FILE)


def main():
    validation = verify_export(EXPORT)
    split_info = verify_split(EXPORT)
    feature_rows, feature_hash = load_feature_rows(split_info["test"], EXPORT)
    rows = existing_predictions(EXPORT, split_info, feature_hash)
    scored_now = rows is None
    if rows is None:
        rows = score_once(feature_rows, EXPORT)
    metrics = compute_metrics(rows)
    payload = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "export_sha256": sha256(EXPORT_FILE),
        "pipeline_sha256": EXPORT["pipeline_sha256"],
        "split_sha256": split_info["split_sha256"],
        "test_keys_sha256": split_info["test_keys_sha256"],
        "feature_file_sha256": feature_hash,
        "scored_now": scored_now,
        "metrics": metrics,
        "predictions": rows,
    }
    if scored_now:
        write_json(PREDICTIONS_FILE, payload)
    write_json(METRICS_FILE, metrics)
    render_report(metrics, EXPORT, split_info, validation, feature_hash, scored_now)
    print(f"correct={metrics['correct']}/{metrics['total']}")
    print(f"accuracy={metrics['accuracy']:.4f} macro_f1={metrics['macro_f1']:.4f} target_met={metrics['target_met']}")
    print(f"report={REPORT_FILE.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()

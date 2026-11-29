"""Run two matched grid-17 SVM fits on the isolated readiness candidate."""

import datetime
import hashlib
import json
import math
import platform
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

from phase4_inputs import FEATURE_COUNT, LABELS
from phase4_runner import GRID

WORKSPACE = Path(__file__).resolve().parent.parent
ROOT = WORKSPACE.parent
OUT = WORKSPACE / "data/processed/candidate-svm-pilot"
CANDIDATE_FILE = OUT / "candidate-features.jsonl"
AUGMENTATION_FILE = OUT / "augmentation-features.jsonl"
CANDIDATE_MANIFEST = OUT / "candidate-manifest.json"
PHASE4_RUN = WORKSPACE / "data/processed/phase-4/run.json"
REPORT = WORKSPACE / "candidate-svm-pilot-report.md"
GRID_INDEX = 17
SETTINGS = GRID[GRID_INDEX]
EXPECTED_SETTINGS = {"kernel": "rbf", "C": 1, "gamma": 0.001, "class_weight": "balanced"}
EXPECTED_COUNTS = {"training_originals": 2029, "training_crops": 9765, "validation_originals": 382,
                   "augmentations": 36}


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def fingerprint(keys):
    return hashlib.sha256(json.dumps(list(keys), sort_keys=True).encode("utf-8")).hexdigest()


def load_jsonl(path):
    rows = {}
    with Path(path).open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            row = json.loads(line)
            if row["path"] in rows:
                raise ValueError(f"Duplicate path at {path}:{number}: {row['path']}")
            vector = row["features"]
            if len(vector) != FEATURE_COUNT or any(type(value) not in (int, float)
                                                    or not math.isfinite(value) for value in vector):
                raise ValueError(f"Invalid feature vector at {path}:{number}")
            rows[row["path"]] = row
    return rows


def samples(rows):
    keys = tuple(sorted(rows))
    return (keys,
            np.stack([np.asarray(rows[key]["features"], dtype=np.float64) for key in keys]),
            np.asarray([rows[key]["species"] for key in keys]))


def load_inputs():
    candidate = load_jsonl(CANDIDATE_FILE)
    augmentations = load_jsonl(AUGMENTATION_FILE)
    originals = {path: row for path, row in candidate.items()
                 if row["split"] == "train" and row["kind"] == "original"}
    crops = {path: row for path, row in candidate.items()
             if row["split"] == "train" and row["kind"] == "crop"}
    validation = {path: row for path, row in candidate.items()
                  if row["split"] == "validation" and row["kind"] == "original"}
    if len(candidate) != len(originals) + len(crops) + len(validation):
        raise ValueError("Candidate contains unexpected split or kind rows")
    counts = {"training_originals": len(originals), "training_crops": len(crops),
              "validation_originals": len(validation), "augmentations": len(augmentations)}
    if counts != EXPECTED_COUNTS:
        raise ValueError(f"Expected {EXPECTED_COUNTS}, found {counts}")
    for path, row in augmentations.items():
        source = originals.get(row["source"])
        if (row["split"] != "train" or row["kind"] != "augmentation" or source is None
                or row["species"] != source["species"] or row["group"] != source["group"]):
            raise ValueError(f"Invalid augmentation provenance: {path}")
    groups = {row["group"] for row in augmentations.values()}
    if len(groups) != 5 or any(row["species"] != "Halophila minor" for row in augmentations.values()):
        raise ValueError("Augmentations do not match the five H. minor observation groups")
    validation_fingerprint = fingerprint(sorted(validation))
    if validation_fingerprint != read_json(PHASE4_RUN)["validation_keys_sha256"]:
        raise ValueError("Validation keys differ from the existing Phase 4 run")
    return originals, crops, validation, augmentations, counts, validation_fingerprint


def evaluate(name, training_rows, validation_keys, validation_features, validation_labels):
    keys, features, labels = samples(training_rows)
    parameters = {key: value for key, value in SETTINGS.items()
                  if key != "gamma" or value is not None}
    pipeline = make_pipeline(StandardScaler(), SVC(**parameters))
    with threadpool_limits(limits=1):
        pipeline.fit(features, labels)
        predictions = pipeline.predict(validation_features)
    report = classification_report(validation_labels, predictions, labels=LABELS,
                                   output_dict=True, zero_division=0)
    minors = [{"path": validation_keys[index], "predicted": predictions[index],
               "correct": bool(predictions[index] == validation_labels[index])}
              for index, label in enumerate(validation_labels) if label == "Halophila minor"]
    if len(minors) != 3:
        raise ValueError(f"Expected three H. minor validation photos, found {len(minors)}")
    joblib.dump(pipeline, OUT / f"{name}.joblib")
    return {
        "training_rows": len(keys),
        "validation_rows": len(validation_keys),
        "accuracy": accuracy_score(validation_labels, predictions),
        "macro_f1": f1_score(validation_labels, predictions, labels=LABELS,
                             average="macro", zero_division=0),
        "per_species": {label: {"recall": report[label]["recall"],
                                "precision": report[label]["precision"],
                                "f1": report[label]["f1-score"],
                                "support": int(report[label]["support"])} for label in LABELS},
        "confusion_matrix": confusion_matrix(validation_labels, predictions, labels=LABELS).tolist(),
        "halophila_minor": {"correct": sum(row["correct"] for row in minors),
                            "support": len(minors), "details": minors},
        "validation_predictions": {path: predictions[index] for index, path in enumerate(validation_keys)},
    }


def render_report(comparison, candidate_manifest, validation_rows):
    first = comparison["fits"]["candidate"]
    second = comparison["fits"]["candidate_plus_augmentations"]
    minor_support = first["halophila_minor"]["support"]
    minor_groups = len({validation_rows[row["path"]]["group"] for row in first["halophila_minor"]["details"]})
    lines = [
        "# MarineSee V2 readiness-candidate SVM pilot",
        "",
        "**Decision: HOLD.** This is a separate proposal-only pilot. The existing Phase 4 run, "
        "dataset, checkpoints, and 471 reserved test photos are unchanged. No full grid was run.",
        "",
        "## Candidate dataset",
        "",
        f"Source: `{candidate_manifest['proposal']}` applied to `{candidate_manifest['source_feature_file']}`.",
        f"- Training originals: {candidate_manifest['counts']['training_originals']:,}",
        f"- Retained training crops: {candidate_manifest['counts']['training_crops']:,}",
        f"- Full validation photos: {candidate_manifest['counts']['validation_originals']:,}",
        "- Applied correction: original `362276411` / photo `661213811` and its eight derived crops "
        "relabeled from *Enhalus acoroides* to *Thalassia hemprichii* in the candidate only.",
        "- Held: six disputed training photos and their 40 derived crops are excluded from the candidate. "
        "The existing `297273950` training hold remains intact.",
        f"- Candidate feature SHA-256: `{candidate_manifest['candidate_feature_sha256']}`",
        f"- Validation keys SHA-256: `{candidate_manifest['validation_keys_sha256']}` "
        f"(identical to the existing Phase 4 run).",
        "",
        "## Augmentation provenance",
        "",
        f"Verified {candidate_manifest['augmentation_provenance']['images']} photometric variants from "
        f"{candidate_manifest['augmentation_provenance']['sources']} eligible *Halophila minor* training "
        f"originals in {candidate_manifest['augmentation_provenance']['groups']} observation groups. "
        "Each source has four variants (brightness and contrast at 0.9 and 1.1); all source and output "
        "hashes match the local manifest. Groups stay in train and introduce no new observations.",
        f"- Augmentation manifest SHA-256: `{candidate_manifest['augmentation_provenance']['manifest_sha256']}`",
        f"- Augmentation feature SHA-256: `{comparison['augmentation_feature_sha256']}`",
        f"- Extractor parity: {len(comparison['extractor_parity'])} frozen-extractor spot-checks; "
        f"maximum absolute difference "
        f"{max(row['max_abs_difference'] for row in comparison['extractor_parity']):.2e}.",
        "",
        "## Matched fits",
        "",
        f"Exactly two SVM fits used grid index {comparison['grid_index']}: "
        f"`kernel={SETTINGS['kernel']}`, `C={SETTINGS['C']}`, `gamma={SETTINGS['gamma']}`, "
        f"`class_weight={SETTINGS['class_weight']}`. Both fits used the same 382 full validation "
        "photos and the same frozen 448-dimension feature extractor.",
        "",
        "| Fit | Training rows | Accuracy | Validation macro F1 | *H. minor* correct |",
        "|---|---:|---:|---:|---:|",
        f"| Candidate as-is | {first['training_rows']:,} | {first['accuracy']:.4f} | "
        f"{first['macro_f1']:.4f} | {first['halophila_minor']['correct']}/{minor_support} |",
        f"| Candidate + 36 augmentations | {second['training_rows']:,} | {second['accuracy']:.4f} | "
        f"{second['macro_f1']:.4f} | {second['halophila_minor']['correct']}/{minor_support} |",
        "",
        f"*H. minor* support is {minor_support} full validation photos from {minor_groups} observation groups.",
        "",
        "## Per-species validation recall",
        "",
        "| Species | Support | Candidate recall | + augmentations recall | Delta |",
        "|---|---:|---:|---:|---:|",
    ]
    for label in LABELS:
        left = first["per_species"][label]
        right = second["per_species"][label]
        lines.append(f"| {label} | {left['support']} | {left['recall']:.4f} | "
                     f"{right['recall']:.4f} | {right['recall'] - left['recall']:+.4f} |")
    lines += [
        "",
        "*H. minor* prediction detail (candidate as-is / candidate plus augmentations):",
        "",
        "| Validation photo | As-is prediction | + augmentations prediction |",
        "|---|---|---|",
    ]
    second_details = {row["path"]: row for row in second["halophila_minor"]["details"]}
    for row in first["halophila_minor"]["details"]:
        other = second_details[row["path"]]
        lines.append(f"| `{row['path']}` | {row['predicted']} "
                     f"({'correct' if row['correct'] else 'wrong'}) | {other['predicted']} "
                     f"({'correct' if other['correct'] else 'wrong'}) |")
    lines += [
        "",
        "## Interpretation",
        "",
        "The augmentations are photometric variants of the same nine source originals, not independent "
        "observations. Compare only these two matched fits; do not treat either as a final model or as "
        "test-set evidence. The 85% target remains unmeasured on the reserved test set, and the overall "
        "readiness recommendation remains HOLD.",
        "",
        "## Artifacts",
        "",
        f"- `{comparison['candidate_feature_file']}`",
        f"- `{comparison['augmentation_feature_file']}`",
        f"- `{comparison['output_dir']}/comparison.json`",
        f"- `{comparison['output_dir']}/candidate.joblib` and "
        f"`{comparison['output_dir']}/candidate_plus_augmentations.joblib`",
        f"- `{comparison['output_dir']}/candidate-manifest.json`",
        f"- `{comparison['output_dir']}/augmentation-extraction.json`",
        f"- This report: `{REPORT.relative_to(ROOT).as_posix()}`",
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")


def main():
    if SETTINGS != EXPECTED_SETTINGS:
        raise ValueError(f"Grid index {GRID_INDEX} changed: {SETTINGS}")
    originals, crops, validation, augmentations, counts, validation_fingerprint = load_inputs()
    candidate_manifest = read_json(CANDIDATE_MANIFEST)
    if candidate_manifest["candidate_feature_sha256"] != sha256(CANDIDATE_FILE):
        raise ValueError("Candidate feature file changed after manifest creation")
    extraction = read_json(OUT / "augmentation-extraction.json")
    if any(row["max_abs_difference"] > 1e-9 for row in extraction["extractor_parity"]):
        raise ValueError("Extractor parity check failed")
    validation_keys, validation_features, validation_labels = samples(validation)
    candidate_rows = {**originals, **crops}
    augmented_rows = {**candidate_rows, **augmentations}
    fit_names = ("candidate", "candidate_plus_augmentations")
    training_sets = (candidate_rows, augmented_rows)
    results = {}
    for name, rows in zip(fit_names, training_sets):
        results[name] = evaluate(name, rows, validation_keys, validation_features, validation_labels)
    comparison = {
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "grid_index": GRID_INDEX,
        "settings": SETTINGS,
        "counts": counts,
        "validation_keys_sha256": validation_fingerprint,
        "candidate_feature_file": str(CANDIDATE_FILE.relative_to(ROOT).as_posix()),
        "candidate_feature_sha256": sha256(CANDIDATE_FILE),
        "augmentation_feature_file": str(AUGMENTATION_FILE.relative_to(ROOT).as_posix()),
        "augmentation_feature_sha256": sha256(AUGMENTATION_FILE),
        "extractor_parity": extraction["extractor_parity"],
        "fits": results,
        "label_order": list(LABELS),
        "versions": {
            "python": platform.python_version(),
            **{name: version(name) for name in
               ("scikit-learn", "numpy", "scipy", "joblib", "threadpoolctl")},
        },
        "output_dir": str(OUT.relative_to(ROOT).as_posix()),
        "test_photos_used": 0,
    }
    (OUT / "comparison.json").write_text(json.dumps(comparison, indent=2, sort_keys=True) + "\n",
                                         encoding="utf-8")
    render_report(comparison, candidate_manifest, validation)
    for name in fit_names:
        fit = results[name]
        print(f"{name}: rows={fit['training_rows']} accuracy={fit['accuracy']:.4f} "
              f"macro_f1={fit['macro_f1']:.4f} minor={fit['halophila_minor']['correct']}/3")
    print(f"report {REPORT}")


if __name__ == "__main__":
    main()

"""Fit and evaluate an SVM on the same incoming split as ResNet-18."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

import joblib
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

BASELINE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASELINE / "src"))
from phase4_runner import GRID, LABELS, _metrics


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def feature_matrix(path, rows, check_metadata=False):
    wanted = {row["path"]: row for row in rows}
    found = {}
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            entry = json.loads(line)
            key = entry["path"]
            if key not in wanted:
                continue
            expected = wanted[key]
            if key in found or (check_metadata and (
                entry["kind"] != "original" or entry["species"] != expected["species"]
                or entry["source"] != expected["source"] or entry["split"] != "train"
            )):
                raise ValueError(f"Unexpected cached feature row: {key}")
            found[key] = entry["features"]
    values = np.asarray([found[row["path"]] for row in rows], dtype=np.float64)
    if values.shape != (len(rows), 448) or not np.isfinite(values).all():
        raise ValueError("Expected 448 finite features per photo")
    return values, [row["species"] for row in rows]


def fit(dataset, run, rows, split_hash, workers):
    archive = BASELINE / "consolidated-originals"
    cached = archive / "original-features.jsonl"
    provenance = json.loads((archive / "svm-originals/run.json").read_text())["input_hashes"]
    if digest(cached) != provenance["feature_file"] or digest(dataset / "split.json") != provenance["split"]:
        raise ValueError("The feature cache does not match its recorded provenance")
    train_rows = [row for row in rows if row["split"] == "train"]
    validation_rows = [row for row in rows if row["split"] == "validation"]
    ordered = train_rows + validation_rows
    for row in ordered:
        if digest(dataset / row["path"]) != row["sha256"]:
            raise ValueError(f"Photo hash mismatch: {row['path']}")
    x, y = feature_matrix(cached, ordered, check_metadata=True)
    cutoff = len(train_rows)
    candidates = run / "candidates"
    candidates.mkdir(parents=True, exist_ok=True)

    def trial(index):
        settings = GRID[index]
        checkpoint = candidates / f"{index:02}.json"
        if checkpoint.exists():
            saved = json.loads(checkpoint.read_text())
            if saved["index"] != index or saved["settings"] != settings:
                raise ValueError(f"Candidate settings changed: {checkpoint}")
            return saved
        parameters = {key: value for key, value in settings.items() if value is not None}
        model = make_pipeline(StandardScaler(), SVC(cache_size=64, **parameters))
        model.fit(x[:cutoff], y[:cutoff])
        result = {"index": index, "settings": settings,
                  **_metrics(y[cutoff:], model.predict(x[cutoff:]))}
        write(checkpoint, result)
        print(f"Candidate {index:02}: validation macro F1 {result['macro_f1']:.4f}", flush=True)
        return result

    with threadpool_limits(limits=1), ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(trial, range(len(GRID))))
        winner = max(results, key=lambda result: (result["macro_f1"], result["accuracy"], -result["index"]))
        parameters = {key: value for key, value in winner["settings"].items() if value is not None}
        model = make_pipeline(StandardScaler(), SVC(cache_size=64, **parameters)).fit(x[:cutoff], y[:cutoff])
    joblib.dump(model, run / "model.joblib", compress=3)
    write(run / "validation.json", results)
    write(run / "selection.json", {
        "winner": winner, "split_sha256": split_hash, "feature_cache_sha256": provenance["feature_file"],
        "model_sha256": digest(run / "model.joblib"), "training_photos": cutoff,
        "validation_photos": len(validation_rows),
    })


def evaluate(run, rows, split_hash):
    if (run / "test.json").exists():
        raise FileExistsError("This run has already evaluated the test split")
    selection = json.loads((run / "selection.json").read_text())
    model_path = run / "model.joblib"
    if selection["split_sha256"] != split_hash or selection["model_sha256"] != digest(model_path):
        raise ValueError("Selected model or split has changed")
    test = [row for row in rows if row["split"] == "test"]
    x, y = feature_matrix(run / "test-features.jsonl", test)
    predicted = joblib.load(model_path).predict(x)
    report = {
        "photos": len(y), "correct": int(np.count_nonzero(np.asarray(y) == predicted)),
        **_metrics(y, predicted),
        "per_species": classification_report(y, predicted, labels=LABELS, output_dict=True, zero_division=0),
        "confusion_matrix_labels": list(LABELS),
        "confusion_matrix": confusion_matrix(y, predicted, labels=LABELS).tolist(),
    }
    write(run / "test.json", report)
    print(f"Incoming test: accuracy {report['accuracy']:.2%}, macro F1 {report['macro_f1']:.4f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "test"))
    parser.add_argument("dataset", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    manifest = args.dataset / "incoming-split-with-test.json"
    split_hash = digest(manifest)
    data = json.loads(manifest.read_text())
    rows = data["photos"]
    counts = {part: sum(row["split"] == part for row in rows) for part in ("train", "validation", "test")}
    if (counts != {"train": 4663, "validation": 999, "test": 999}
            or len({row["path"] for row in rows}) != 6661
            or len({row["sha256"] for row in rows}) != 6661
            or any(row["batch"] != "incoming" or row["species"] not in LABELS for row in rows)
            or digest(args.dataset / "split.json") != data["source_split_sha256"]):
        raise ValueError("Unexpected incoming split")
    if args.stage == "fit":
        if (args.run / "selection.json").exists():
            raise FileExistsError("Use a new run directory for a fresh fit")
        fit(args.dataset, args.run, rows, split_hash, args.workers)
    else:
        evaluate(args.run, rows, split_hash)


if __name__ == "__main__":
    main()

"""Sequential, resumable Version 2 SVM comparison on precomputed features."""

import hashlib
import json
import os
import platform
import time
from concurrent.futures import ThreadPoolExecutor, wait
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

from phase4_artifacts import copy_artifact, read_candidate, read_json, save_pipeline, write_json
from phase4_inputs import EXTRACTOR, LABELS, TRAINING_SETS, sha256
from phase4_report import save_comparison_html


GRID = [
    {"kernel": kernel, "C": c, "gamma": gamma, "class_weight": weight}
    for kernel, gammas in (("linear", (None,)), ("rbf", (0.0001, 0.001, 0.01)))
    for c in (0.1, 1, 10, 100)
    for gamma in gammas
    for weight in (None, "balanced")
]
SMOKE_INDEX = GRID.index({"kernel": "rbf", "C": 1, "gamma": 0.001, "class_weight": None})
CANDIDATES = [(name, index) for name in TRAINING_SETS for index in range(len(GRID))]
SMOKE_CANDIDATES = [(name, SMOKE_INDEX) for name in TRAINING_SETS]
EXECUTION_ORDER = SMOKE_CANDIDATES + [candidate for candidate in CANDIDATES
                                      if candidate not in SMOKE_CANDIDATES]
RBF_FIRST_ORDER = SMOKE_CANDIDATES + sorted(
    EXECUTION_ORDER[len(SMOKE_CANDIDATES):],
    key=lambda candidate: GRID[candidate[1]]["kernel"] != "rbf",
)
EXTRACTOR_SOURCE = Path(__file__).with_name(EXTRACTOR["implementation"])


def _fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()


def _metrics(labels, predictions):
    return {
        "accuracy": accuracy_score(labels, predictions),
        "macro_f1": f1_score(labels, predictions, labels=LABELS, average="macro", zero_division=0),
    }


def _evaluate(settings, train, validation):
    svc_parameters = {key: value for key, value in settings.items()
                      if key != "gamma" or value is not None}
    pipeline = make_pipeline(StandardScaler(), SVC(**svc_parameters))
    with threadpool_limits(limits=1):
        pipeline.fit(train.features, train.labels)
        workers = min(8, os.cpu_count() or 1)
        if workers > 1 and len(train.keys) >= 4096:
            batches = np.array_split(train.features, workers)
            with ThreadPoolExecutor(max_workers=workers) as pool:
                train_predictions = np.concatenate(list(pool.map(pipeline.predict, batches)))
        else:
            train_predictions = pipeline.predict(train.features)
        predictions = pipeline.predict(validation.features)
    report = classification_report(validation.labels, predictions, labels=LABELS,
                                   output_dict=True, zero_division=0)
    return pipeline, {
        "training": _metrics(train.labels, train_predictions),
        "validation": _metrics(validation.labels, predictions),
        "per_species": {label: report[label] for label in LABELS},
        "confusion_matrix": confusion_matrix(validation.labels, predictions, labels=LABELS).tolist(),
        "validation_predictions": predictions.tolist(),
    }


def _rank(record):
    scores = record["validation"]
    return (-scores["macro_f1"], -scores["accuracy"],
            TRAINING_SETS.index(record["training_set"]), record["grid_index"])


class Phase4Run:
    """One sequential writer per output directory."""

    def __init__(self, output_dir, features):
        self.output = Path(output_dir)
        self.features = features
        training_sets = [name for name in TRAINING_SETS if name in features.training]
        if not training_sets or set(training_sets) != features.training.keys():
            raise ValueError("Invalid training sets")
        self.candidates = [candidate for candidate in CANDIDATES if candidate[0] in training_sets]
        execution_order = [candidate for candidate in EXECUTION_ORDER if candidate[0] in training_sets]
        self.config = {
            "format_version": 1,
            "input_hashes": features.input_hashes,
            "counts": features.counts,
            "hyperparameter_grid": GRID,
            "training_sets": training_sets,
            "execution_order": [list(candidate) for candidate in execution_order],
            "label_order": list(LABELS),
            "feature_extractor": {**EXTRACTOR, "sha256": sha256(EXTRACTOR_SOURCE)},
            "validation_keys_sha256": _fingerprint(features.validation.keys),
            "versions": {
                "python": platform.python_version(),
                **{name: version(name) for name in
                   ("scikit-learn", "numpy", "scipy", "joblib", "threadpoolctl")},
            },
        }
        self.signature = _fingerprint(self.config)
        manifest = self.output / "run.json"
        if manifest.exists():
            existing = read_json(manifest)
            changed = [key for key in self.config if self.config[key] != existing.get(key)]
            if existing != self.config:
                raise ValueError(f"Run metadata does not match at {manifest}. Changed fields: {changed}. "
                                 "Restore the saved inputs and versions or choose a new output directory.")
        else:
            if self.output.exists() and any(
                not path.name.startswith(".run.json.") for path in self.output.iterdir()
            ):
                raise ValueError(f"Run manifest missing from nonempty directory: {self.output}")
            write_json(manifest, self.config)
        self.records = self._scan()

    def _candidate_dir(self, name, index):
        return self.output / "candidates" / name / f"{index:02d}"

    def _candidate_metadata(self, name, index):
        return {
            "run_signature": self.signature,
            "training_set": name,
            "grid_index": index,
            "settings": GRID[index],
            "training_count": len(self.features.training[name].keys),
            "validation_count": len(self.features.validation.keys),
            "validation_keys_sha256": self.config["validation_keys_sha256"],
        }

    def _scan(self):
        records = {}
        for name, index in self.candidates:
            expected = self._candidate_metadata(name, index)
            record = read_candidate(self._candidate_dir(name, index), expected)
            if record is not None:
                records[name, index] = record
        return records

    def run(self, progress, smoke_only=False, heartbeat_seconds=1, rbf_first=False):
        """Call progress(event, completed, candidate, elapsed, record) on the caller thread."""
        if heartbeat_seconds <= 0:
            raise ValueError("Heartbeat interval must be positive")
        order = RBF_FIRST_ORDER if rbf_first else EXECUTION_ORDER
        if smoke_only:
            order = SMOKE_CANDIDATES
        progress("ready", len(self.records), None, 0, None)
        pool = ThreadPoolExecutor(max_workers=1)
        try:
            for candidate in order:
                if candidate[0] not in self.features.training:
                    continue
                if candidate in self.records:
                    progress("skipped", len(self.records), candidate, 0, self.records[candidate])
                    continue
                name, index = candidate
                started = time.perf_counter()
                progress("fitting", len(self.records), candidate, 0, None)
                future = pool.submit(_evaluate, GRID[index], self.features.training[name],
                                     self.features.validation)
                while not wait([future], timeout=heartbeat_seconds).done:
                    progress("fitting", len(self.records), candidate, time.perf_counter() - started, None)
                pipeline, metrics = future.result()
                elapsed = time.perf_counter() - started
                progress("saving", len(self.records), candidate, elapsed, None)
                record = self._save(name, index, pipeline, metrics, elapsed)
                self.records[candidate] = record
                progress("completed", len(self.records), candidate, elapsed, record)
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    def _save(self, name, index, pipeline, metrics, elapsed):
        directory = self._candidate_dir(name, index)
        model_path = directory / "pipeline.joblib"
        save_pipeline(model_path, pipeline)
        record = {**self._candidate_metadata(name, index), **metrics, "elapsed_seconds": elapsed,
                  "pipeline_sha256": sha256(model_path)}
        write_json(directory / "result.json", record)
        return record

    def matches(self):
        matches = []
        for index, settings in enumerate(GRID):
            baseline = self.records.get((TRAINING_SETS[0], index))
            crops = self.records.get((TRAINING_SETS[1], index))
            if baseline is None or crops is None:
                continue
            row = {"grid_index": index, **settings}
            for metric in ("accuracy", "macro_f1"):
                row[f"originals_{metric}"] = baseline["validation"][metric]
                row[f"with_crops_{metric}"] = crops["validation"][metric]
                row[f"delta_{metric}"] = row[f"with_crops_{metric}"] - row[f"originals_{metric}"]
            matches.append(row)
        return matches

    def best_by_training_set(self):
        return {name: min((record for (training_set, _), record in self.records.items()
                           if name == training_set), key=_rank)
                for name in TRAINING_SETS if any(key[0] == name for key in self.records)}

    def finalize(self):
        self.records = self._scan()
        matches = self.matches()
        if len(self.records) != len(self.candidates):
            raise ValueError(f"Expected {len(self.candidates)} complete fits, found {len(self.records)}")
        validation = self.features.validation
        for record in self.records.values():
            predictions = record["validation_predictions"]
            if (len(predictions) != len(validation.keys) or not set(predictions) <= set(LABELS)
                    or _metrics(validation.labels, predictions) != record["validation"]):
                raise ValueError(f"Invalid saved validation results for {record['training_set']} "
                                 f"grid index {record['grid_index']}")
        winner = min(self.records.values(), key=_rank)
        winner_dir = self._candidate_dir(winner["training_set"], winner["grid_index"])
        export = self.output / "winner"
        model_path = export / "pipeline.joblib"
        copy_artifact(winner_dir / "pipeline.joblib", model_path)
        copy_artifact(EXTRACTOR_SOURCE, export / EXTRACTOR_SOURCE.name)
        if sha256(model_path) != winner["pipeline_sha256"]:
            raise ValueError("Exported pipeline hash differs from the saved winner")
        if sha256(export / EXTRACTOR_SOURCE.name) != self.config["feature_extractor"]["sha256"]:
            raise ValueError("Exported extractor hash differs from the run manifest")
        reloaded = joblib.load(model_path)
        if (reloaded.classes_.tolist() != list(LABELS)
                or reloaded.predict(validation.features).tolist() != winner["validation_predictions"]):
            raise ValueError("Reloaded winner failed the validation prediction check")
        comparison = {
            "run_signature": self.signature,
            "validation_keys_sha256": self.config["validation_keys_sha256"],
            "candidate_results": [self.records[key] for key in self.candidates],
            "matched_comparisons": matches,
            "best_by_training_set": self.best_by_training_set(),
        }
        write_json(self.output / "comparison.json", comparison)
        save_comparison_html(self.output / "comparison.html", comparison, winner)
        write_json(export / "validation-report.json", {
            **self.config,
            "run_signature": self.signature,
            "winner": winner,
            "validation_keys": list(validation.keys),
            "validation_labels": validation.labels.tolist(),
            "export_verified": True,
        })
        return winner

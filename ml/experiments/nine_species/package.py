"""Write and verify the frozen model bundle and its inference contract."""

import json
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np

from . import features
from .features import FEATURE_SPEC, extract_features
from .modeling import LABELS
from .records import read_record, sha256, write_record

MODEL = "svm_nine_species.joblib"
LOCK = "lock.json"
PARITY = "inference_parity.json"
LIBRARIES = ("numpy", "pillow", "scikit-image", "scikit-learn", "scipy", "joblib")


def feature_source_hash():
    return sha256(Path(features.__file__).read_text(encoding="utf-8").encode())


def freeze(bundle, model, config, split_hash, *, development_only=False):
    joblib.dump(model, bundle / MODEL, compress=3)
    lock = {
        "format": "marinesee-nine-species-prototype-v1",
        "status": "exploratory",
        "split_sha256": split_hash,
        "model_sha256": sha256((bundle / MODEL).read_bytes()),
        "trials_sha256": sha256((bundle / "trials.json").read_bytes()),
        "feature_source_sha256": feature_source_hash(),
        "feature_spec": FEATURE_SPEC,
        "labels": list(LABELS),
        "svm": config,
        "fitted_class_weight": model.named_steps["svc"].class_weight,
        "augmentation": False,
        "probability": False,
        "versions": {name: version(name) for name in LIBRARIES},
    }
    if development_only:
        lock["evaluation_scope"] = "development_only"
    write_record(bundle / LOCK, lock)


def load_bundle(bundle):
    lock = read_record(bundle / LOCK)
    if (lock["feature_spec"] != FEATURE_SPEC or lock["labels"] != list(LABELS)
            or lock["feature_source_sha256"] != feature_source_hash()):
        raise ValueError("Prototype feature or label contract mismatch")
    for name, expected in lock["versions"].items():
        if version(name) != expected:
            raise ValueError(f"Prototype requires {name}=={expected}. See lock.json.")
    model_path = bundle / MODEL
    if sha256(model_path.read_bytes()) != lock["model_sha256"]:
        raise ValueError("Prototype model digest mismatch")
    model = joblib.load(model_path)
    svc = model.named_steps["svc"]
    params = lock["svm"] | {"class_weight": lock["fitted_class_weight"]}
    if (list(model.classes_) != lock["labels"] or model.n_features_in_ != FEATURE_SPEC["length"]
            or any(svc.get_params()[key] != val for key, val in params.items())
            or svc.probability != lock["probability"]):
        raise ValueError("Fitted model differs from the locked contract")
    return model, lock


def result(model, vector):
    rows = vector.reshape(1, -1)
    scores = model.decision_function(rows)[0]
    return {
        "label": model.predict(rows)[0],
        "decision_scores": dict(zip(LABELS, map(float, scores))),
        "feature_sha256": sha256(np.asarray(vector, dtype="<f8").tobytes()),
    }


def predict(bundle, paths):
    model, _ = load_bundle(bundle)
    return [result(model, extract_features(path.read_bytes())) for path in paths]


def verify_parity(bundle, model, root, development, vectors):
    samples = [min((row for row in development if row["label"] == label),
                   key=lambda row: (row["quality"] != "cleared", row["path"])) for label in LABELS]
    process = subprocess.run(
        [sys.executable, "-B", "-m", "ml.experiments.nine_species", "predict", "--bundle", str(bundle),
         *(str(root / row["path"]) for row in samples)],
        check=True, capture_output=True, text=True,
    )
    actual = json.loads(process.stdout)
    expected = [result(model, vectors[row["path"]]) for row in samples]
    if actual != expected:
        raise ValueError("Reloaded inference differs from the training feature or prediction path")
    write_record(bundle / PARITY, {
        "passed": True, "photos": len(samples), "all_features_bit_exact": True,
        "all_predictions_and_decision_scores_exact": True,
        "lock_sha256": sha256((bundle / LOCK).read_bytes()),
        "development_sample_sha256_by_species": {row["label"]: row["image_sha256"] for row in samples},
    })

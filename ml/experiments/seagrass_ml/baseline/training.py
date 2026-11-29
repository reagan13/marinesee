"""Phase 1 baseline training orchestration.

Same pipeline order and values as ml/src/train_curated.py, writing only to the
candidate directory. No selection decision ever uses the test split.
"""

from __future__ import annotations

import gc
import json
import time
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ml.experiments.seagrass_ml.baseline.context import utc_stamp
from ml.experiments.seagrass_ml.baseline.pipeline import (
    featurize,
    load_many,
    top_calls,
    tune,
)
from ml.experiments.seagrass_ml.baseline.record import (
    MAX_PER_CLASS,
    SHAPE_GATE,
    STUDY_TEST_ACCURACY,
    V1_VAL_MACRO_F1,
)
from ml.src.augment import AUGMENT_SPEC, augment_train
from ml.src.dataset_contract import (
    HELD_OUT_SPECIES,
    IMAGE_SIZE,
    SPLIT_SEED,
    TRAIN_VARIANT,
    TRAINABLE_SPECIES,
)
from ml.src.features import feature_spec
from ml.src.identify import acceptance, choose_retake_threshold
from ml.src.preprocess import cap_per_class, list_labeled_images
from ml.src.select_frames import select_leaf_frames
from ml.src.split import split_labels
from ml.src.train_svm import evaluate, export_artifacts, make_pipeline
from ml.src.tune_svm import best, best_params

from ml.experiments.seagrass_ml.common.manifest import build_manifest, write_manifest


@dataclass
class RunResult:
    metrics: dict[str, Any]
    manifest: dict[str, Any]
    selection: dict[str, Any]
    started_at: str
    finished_at: str
    elapsed_seconds: float
    fit_seconds: float


def build_or_load_manifest(data_root: Path, out_dir: Path, reuse: bool) -> dict[str, Any]:
    path = out_dir / "split_manifest.json"
    if reuse and path.is_file():
        manifest = json.loads(path.read_text(encoding="utf-8"))
        print("loaded existing manifest", path)
        return manifest
    print("building manifest...")
    manifest = build_manifest(
        data_root,
        species=TRAINABLE_SPECIES,
        variant=TRAIN_VARIANT,
        max_per_class=MAX_PER_CLASS,
        seed=SPLIT_SEED,
        progress=True,
    )
    write_manifest(manifest, out_dir)
    print("manifest hash", manifest["manifest_sha256"])
    return manifest


def _loss_note(
    selection: dict[str, Any], version: str, val_macro: float, test_accuracy: float
) -> str:
    waived = selection["habitat_waived"]
    study_met = test_accuracy >= STUDY_TEST_ACCURACY
    return (
        "Curated retrain on leaf-visible frames. Habitat drops when the top of the frame "
        f"is sky-like (sky fraction >= {selection['habitat_sky_fraction']}) and the green "
        f"mask is under {selection['habitat_max_plant_fraction']}. "
        f"Habitat waived for: {', '.join(waived) if waived else 'none'}. "
        f"Exact duplicate files dropped: {selection['duplicates_dropped']}. "
        f"Train-only augment, at most {AUGMENT_SPEC['copies_per_photo']} copies per photo. "
        f"Feature {version}. Validation macro F1 {val_macro:.3f} against locked v1 "
        f"{V1_VAL_MACRO_F1:.3f}. Held-out test accuracy {test_accuracy:.3f} is on this "
        "selected set. The locked run on the unfiltered set was test accuracy 0.421. "
        + (
            "Held-out test accuracy meets the study line of 0.85."
            if study_met
            else "Held-out test accuracy is below the study line of 0.85."
        )
    )


def run_training(
    data_root: Path, out_dir: Path, manifest: dict[str, Any], *, reuse_manifest: bool
) -> RunResult:
    started_dt = datetime.now(timezone.utc)
    started_at = utc_stamp(started_dt)
    listed = list_labeled_images(data_root)
    kept, selection = select_leaf_frames(listed)
    print("listed", len(listed), dict(Counter(slug for _, slug in listed)))
    print("kept", selection["kept"], "dropped", selection["dropped"])
    pairs = cap_per_class(kept, MAX_PER_CLASS, seed=SPLIT_SEED)
    print("after cap", len(pairs), dict(Counter(slug for _, slug in pairs)))

    train_p, val_p, test_p, split_train_y, split_val_y, test_y = split_labels(
        [path for path, _ in pairs], [slug for _, slug in pairs], seed=SPLIT_SEED
    )
    train_img, train_y, train_failed = load_many(train_p, split_train_y, "train")
    val_img, val_y, val_failed = load_many(val_p, split_val_y, "val")
    real_train_counts = dict(Counter(train_y))
    train_img, train_y = augment_train(train_img, train_y, seed=SPLIT_SEED)

    version = "v2"
    x_train = featurize(train_img, "train", version)
    x_val = featurize(val_img, "val", version)
    del train_img, val_img
    gc.collect()
    tuning_rows = tune(x_train, train_y, x_val, val_y, version)
    winner = best(tuning_rows)
    v2_f1 = float(winner["val_macro_f1"])
    v3_f1 = None
    print(f"v2 val macro F1 {v2_f1:.4f}")

    if v2_f1 < SHAPE_GATE:
        print("validation macro F1 under 0.55; adding blade and tip features")
        held_train_y, held_val_y = list(train_y), list(val_y)
        train_img, v3_train_y, _ = load_many(train_p, split_train_y, "train")
        val_img, v3_val_y, _ = load_many(val_p, split_val_y, "val")
        train_img, v3_train_y = augment_train(train_img, v3_train_y, seed=SPLIT_SEED)
        x_train_v3 = featurize(train_img, "train", "v3")
        x_val_v3 = featurize(val_img, "val", "v3")
        del train_img, val_img
        gc.collect()
        rows_v3 = tune(x_train_v3, v3_train_y, x_val_v3, v3_val_y, "v3")
        challenger = best(rows_v3)
        v3_f1 = float(challenger["val_macro_f1"])
        print(f"v3 val macro F1 {v3_f1:.4f}")
        if v3_f1 > v2_f1:
            version = "v3"
            del x_train, x_val
            x_train, x_val = x_train_v3, x_val_v3
            train_y, val_y = v3_train_y, v3_val_y
            tuning_rows, winner = rows_v3, challenger
        else:
            del x_train_v3, x_val_v3
            train_y, val_y = held_train_y, held_val_y
            print("v2 remains the validation winner")
        gc.collect()

    params = best_params(tuning_rows)
    print("winner", version, params, "val macro F1", f"{float(winner['val_macro_f1']):.4f}")

    model = make_pipeline(SPLIT_SEED, probability=True, **params)
    t0 = time.perf_counter()
    model.fit(x_train, train_y)
    fit_seconds = time.perf_counter() - t0

    val_conf, val_correct = top_calls(model, x_val, val_y)
    retake = choose_retake_threshold(val_conf, val_correct)
    threshold = float(retake["threshold"])
    print("retake threshold", f"{threshold:.2f}", "val accepted acc", retake["accuracy"])

    test_img, test_y_loaded, test_failed = load_many(test_p, test_y, "test")
    x_test = featurize(test_img, "test", version)
    del test_img
    gc.collect()
    results = {
        name: evaluate(model, features, labels)
        for name, features, labels in (
            ("train", x_train, train_y),
            ("val", x_val, val_y),
            ("test", x_test, test_y_loaded),
        )
    }
    test_conf, test_correct = top_calls(model, x_test, test_y_loaded)
    test_accepted = acceptance(test_conf, test_correct, threshold)
    for name in ("train", "val", "test"):
        macro = results[name]["report"]["macro avg"]["f1-score"]
        print(f"{name} acc {results[name]['accuracy']:.4f}  macro F1 {macro:.4f}")

    finished_dt = datetime.now(timezone.utc)
    val_macro = float(winner["val_macro_f1"])
    test_accuracy = float(results["test"]["accuracy"])
    metrics = {
        "kind": "svm",
        "runtime": "local",
        "recorded_at": utc_stamp(finished_dt),
        "started_at": started_at,
        "finished_at": utc_stamp(finished_dt),
        "elapsed_seconds": round((finished_dt - started_dt).total_seconds(), 1),
        "data_root": str(data_root),
        "max_per_class": MAX_PER_CLASS,
        "split_seed": SPLIT_SEED,
        "image_size": IMAGE_SIZE,
        "variant": TRAIN_VARIANT,
        "feature_version": version,
        "feature_spec": feature_spec(version),
        "augment": AUGMENT_SPEC,
        "selection": {
            "habitat_sky_fraction": selection["habitat_sky_fraction"],
            "habitat_max_plant_fraction": selection["habitat_max_plant_fraction"],
            "min_kept_per_class": selection["min_kept_per_class"],
            "classes_below_minimum": selection["classes_below_minimum"],
            "habitat_frames_kept_by_waiver": selection["habitat_frames_kept_by_waiver"],
            "skip_reasons": selection["skip_reasons"],
            "by_slug_listed": selection["by_slug_listed"],
        },
        "classes": list(TRAINABLE_SPECIES),
        "held_out": list(HELD_OUT_SPECIES),
        "listed": selection["listed"],
        "kept": selection["kept"],
        "skipped": selection["dropped"],
        "duplicates_dropped": selection["duplicates_dropped"],
        "habitat_waived": selection["habitat_waived"],
        "by_slug_kept": selection["by_slug_kept"],
        "by_slug_dropped": selection["by_slug_dropped"],
        "images_this_run": len(pairs),
        "load_failed": {"train": train_failed, "val": val_failed, "test": test_failed},
        "n_train": len(train_y),
        "n_val": len(val_y),
        "n_test": len(test_y_loaded),
        "train_real_counts": real_train_counts,
        "train_class_counts": dict(Counter(train_y)),
        "v2_val_macro_f1": v2_f1,
        "v3_val_macro_f1": v3_f1,
        "shape_gate": SHAPE_GATE,
        "best_val_macro_f1": val_macro,
        "v1_val_macro_f1": V1_VAL_MACRO_F1,
        "best_params": params,
        "tuning_rows": tuning_rows,
        "fit_seconds": round(fit_seconds, 1),
        "train_accuracy": results["train"]["accuracy"],
        "val_accuracy": results["val"]["accuracy"],
        "test_accuracy": test_accuracy,
        "train_report": results["train"]["report"],
        "val_report": results["val"]["report"],
        "test_report": results["test"]["report"],
        "confusion_matrix_test": results["test"]["confusion_matrix"],
        "retake_threshold": threshold,
        "retake_rule": retake["rule"],
        "retake_study_line_met": bool(retake["study_line_met"]),
        "val_accepted_accuracy": retake["accuracy"],
        "val_accepted_coverage": float(retake["coverage"]),
        "test_accepted_accuracy": test_accepted["accuracy"],
        "test_accepted_coverage": float(test_accepted["coverage"]),
        "study_target_accuracy": STUDY_TEST_ACCURACY,
        "study_line_met": test_accuracy >= STUDY_TEST_ACCURACY,
        "prior_locked_test_accuracy": 0.421,
        "loss_note": _loss_note(selection, version, val_macro, test_accuracy),
    }
    export_artifacts(
        model,
        metrics,
        out_dir,
        filename="svm_seagrass_phase01.joblib",
        feature_spec=feature_spec(version),
    )
    return RunResult(
        metrics=metrics,
        manifest=manifest,
        selection=selection,
        started_at=started_at,
        finished_at=utc_stamp(finished_dt),
        elapsed_seconds=metrics["elapsed_seconds"],
        fit_seconds=metrics["fit_seconds"],
    )

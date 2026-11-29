"""A2_current reproduction evidence against frozen Phase 2 C1 (read-only)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from . import config

MODEL_ARRAYS = ("support_vectors_", "dual_coef_", "intercept_")
SCALER_ARRAYS = ("mean_", "scale_")


def _array_equal(left: np.ndarray, right: np.ndarray) -> bool:
    return bool(left.shape == right.shape and np.array_equal(left, right))


def check_reproduction(a2_result: dict[str, Any]) -> dict[str, Any]:
    c1_dir = config.PHASE2_C1_DIR
    reference_metrics = json.loads((c1_dir / "metrics.json").read_text(encoding="utf-8"))
    ref_val = reference_metrics["validation_metrics"]
    a2_val = a2_result["metrics"]["validation_metrics"]
    delta_f1 = abs(a2_val["macro_f1"] - config.PHASE2_C1_VAL_MACRO_F1)
    delta_acc = abs(a2_val["accuracy"] - config.PHASE2_C1_VAL_ACCURACY)

    a2_model = a2_result["evaluation"]["model"]
    c1_model = joblib.load(c1_dir / "model.joblib")
    svm_results: dict[str, bool] = {}
    for name in MODEL_ARRAYS:
        svm_results[name] = _array_equal(
            np.asarray(getattr(a2_model.named_steps["svm"], name)),
            np.asarray(getattr(c1_model.named_steps["svm"], name)),
        )
    scaler_results = {
        name: _array_equal(
            np.asarray(getattr(a2_model.named_steps["scaler"], name)),
            np.asarray(getattr(c1_model.named_steps["scaler"], name)),
        )
        for name in SCALER_ARRAYS
    }
    model_match = all(svm_results.values()) and all(scaler_results.values())
    return {
        "reference": {
            "metrics_path": str(c1_dir / "metrics.json"),
            "model_path": str(c1_dir / "model.joblib"),
            "val_accuracy": config.PHASE2_C1_VAL_ACCURACY,
            "val_macro_f1": config.PHASE2_C1_VAL_MACRO_F1,
            "reference_recorded_val_accuracy": ref_val["accuracy"],
            "reference_recorded_val_macro_f1": ref_val["macro_f1"],
        },
        "observed": {
            "val_accuracy": a2_val["accuracy"],
            "val_macro_f1": a2_val["macro_f1"],
        },
        "abs_delta_val_accuracy": delta_acc,
        "abs_delta_val_macro_f1": delta_f1,
        "metrics_match": delta_f1 <= 1e-12 and delta_acc <= 1e-12,
        "svm_array_equal": svm_results,
        "scaler_array_equal": scaler_results,
        "model_arrays_match": model_match,
        "pass": delta_f1 <= 1e-12 and delta_acc <= 1e-12 and model_match,
        "note": "Model arrays compared exactly; same sklearn version and cached train features.",
    }

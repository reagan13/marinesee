"""Fixed-SVM evaluation for Phase 4 feature candidates."""

from __future__ import annotations

import json
import time
from typing import Any

import joblib
import numpy as np
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from . import config
from .data import digest


def make_estimator(condition: config.FeatureCondition) -> Pipeline:
    steps: list[tuple[str, Any]] = [("scaler", StandardScaler())]
    if condition.transform == "select":
        steps.append(
            (
                "select",
                SelectKBest(score_func=f_classif, k=int(condition.select_k or 0)),
            )
        )
    elif condition.transform == "pca":
        from sklearn.decomposition import PCA

        steps.append(
            (
                "pca",
                PCA(
                    n_components=int(condition.pca_components or 0),
                    random_state=config.RANDOM_STATE,
                ),
            )
        )
    steps.append(
        (
            "svm",
            SVC(
                kernel=str(config.BEST_PARAMS["kernel"]),
                C=float(config.BEST_PARAMS["C"]),
                gamma=float(config.BEST_PARAMS["gamma"]),
                class_weight=config.CLASS_WEIGHT,
                probability=config.PROBABILITY,
                random_state=config.RANDOM_STATE,
            ),
        )
    )
    return Pipeline(steps)


def metrics_for(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, Any]:
    labels = sorted({str(value) for value in y_true})
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=0
    )
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "per_class": {
            label: {
                "precision": float(precision[index]),
                "recall": float(recall[index]),
                "f1": float(f1[index]),
                "support": int(support[index]),
            }
            for index, label in enumerate(labels)
        },
    }


def transformed_val(model: Pipeline, x_val: np.ndarray) -> np.ndarray:
    if any(name in model.named_steps for name in ("select", "pca")):
        return np.asarray(model[:-1].transform(x_val))
    return np.asarray(x_val)


def fit_and_evaluate(
    condition: config.FeatureCondition,
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
) -> dict[str, Any]:
    estimator = make_estimator(condition)
    started = time.perf_counter()
    estimator.fit(x_train, y_train)
    fit_seconds = time.perf_counter() - started
    train_pred = estimator.predict(x_train)
    val_pred = estimator.predict(x_val)
    transformed = transformed_val(estimator, x_val)
    spec = config.transformed_feature_spec(condition)
    if "select" in estimator.named_steps:
        selected = estimator.named_steps["select"].get_support(indices=True)
        spec["selected_source_indices"] = [int(value) for value in selected]
        spec["scores"] = [float(value) for value in estimator.named_steps["select"].scores_]
    if "pca" in estimator.named_steps:
        pca = estimator.named_steps["pca"]
        spec["explained_variance_ratio"] = [float(value) for value in pca.explained_variance_ratio_]
        spec["explained_variance_total"] = float(np.sum(pca.explained_variance_ratio_))
    spec["model_input_length"] = int(transformed.shape[1])
    spec["scaler"] = "StandardScaler fit on train only"
    return {
        "condition": condition,
        "estimator": estimator,
        "fit_seconds": round(float(fit_seconds), 3),
        "train_metrics": metrics_for(y_train, train_pred),
        "validation_metrics": metrics_for(y_val, val_pred),
        "confusion_matrix_val": confusion_matrix(y_val, val_pred, labels=sorted(set(y_val))).tolist(),
        "labels": sorted(set(y_val)),
        "feature_spec": spec,
        "transformed_val_features_digest": digest(np.asarray(transformed)),
        "source_val_features_digest": digest(x_val),
        "val_pred": val_pred,
    }


def _array_equal(left: Any, right: Any) -> bool:
    return bool(np.array_equal(np.asarray(left), np.asarray(right)))


def control_reproduction(
    control_result: dict[str, Any], x_val: np.ndarray
) -> dict[str, Any]:
    reference_path = config.PHASE3_A2_MODEL
    metrics_path = config.PHASE3_A2_METRICS
    if not reference_path.is_file() or not metrics_path.is_file():
        return {
            "reference_path": str(reference_path),
            "reference_metrics_path": str(metrics_path),
            "passed": False,
            "error": "Phase 3 A2 reference artifacts are missing",
        }
    reference = joblib.load(reference_path)
    reference_metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    reference_val = reference_metrics["validation_metrics"]
    observed = control_result["validation_metrics"]
    observed_estimator = control_result["estimator"]

    metric_matches = {
        "accuracy": float(observed["accuracy"]) == float(reference_val["accuracy"]),
        "macro_f1": float(observed["macro_f1"]) == float(reference_val["macro_f1"]),
    }
    reference_pred = reference.predict(x_val)
    observed_pred = control_result["val_pred"]
    arrays = {
        "support_vectors": _array_equal(
            reference.named_steps["svm"].support_vectors_,
            observed_estimator.named_steps["svm"].support_vectors_,
        ),
        "dual_coef": _array_equal(
            reference.named_steps["svm"].dual_coef_,
            observed_estimator.named_steps["svm"].dual_coef_,
        ),
        "intercept": _array_equal(
            reference.named_steps["svm"].intercept_, observed_estimator.named_steps["svm"].intercept_
        ),
        "scaler_mean": _array_equal(
            reference.named_steps["scaler"].mean_, observed_estimator.named_steps["scaler"].mean_
        ),
        "scaler_scale": _array_equal(
            reference.named_steps["scaler"].scale_, observed_estimator.named_steps["scaler"].scale_
        ),
    }
    pred_match = bool(np.array_equal(reference_pred, observed_pred))
    passed = bool(all(metric_matches.values()) and all(arrays.values()) and pred_match)
    return {
        "reference_path": str(reference_path),
        "reference_metrics_path": str(metrics_path),
        "reference_metrics": {
            "accuracy": float(reference_val["accuracy"]),
            "macro_f1": float(reference_val["macro_f1"]),
        },
        "observed_metrics": {
            "accuracy": float(observed["accuracy"]),
            "macro_f1": float(observed["macro_f1"]),
        },
        "metric_matches": metric_matches,
        "model_arrays_match": arrays,
        "predictions_match": pred_match,
        "passed": passed,
    }


def selector_train_only_probe(
    result: dict[str, Any], x_train: np.ndarray, y_train: np.ndarray, x_val: np.ndarray
) -> dict[str, Any]:
    condition = result["condition"]
    if condition.transform not in ("select", "pca"):
        return {"applicable": False, "passed": True}
    estimator = result["estimator"]
    scaler = estimator.named_steps["scaler"]
    scaled_train = scaler.transform(x_train)
    scaled_val = scaler.transform(x_val)
    if condition.transform == "select":
        fresh = SelectKBest(score_func=f_classif, k=int(condition.select_k or 0))
        fitted = estimator.named_steps["select"]
    else:
        from sklearn.decomposition import PCA

        fresh = PCA(n_components=int(condition.pca_components or 0), random_state=config.RANDOM_STATE)
        fitted = estimator.named_steps["pca"]
    if condition.transform == "select":
        fresh.fit(scaled_train, y_train)
    else:
        fresh.fit(scaled_train)
    fresh_val = fresh.transform(scaled_val)
    fitted_val = fitted.transform(scaled_val)
    if condition.transform == "pca":
        same = bool(np.allclose(fresh_val, fitted_val, atol=1e-10, rtol=1e-10))
    else:
        same = bool(
            np.array_equal(fresh_val, fitted_val)
            and np.array_equal(fresh.get_support(indices=True), fitted.get_support(indices=True))
        )
    return {
        "applicable": True,
        "method": condition.transform,
        "fit_rows": int(len(y_train)),
        "val_rows_used_for_fit": 0,
        "fresh_train_only_matches_fitted": bool(same),
        "passed": bool(same),
    }

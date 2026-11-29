"""Phase 4 self tests: feature contract, selectors, schemas, test lock.

No dataset image is opened here; synthetic arrays are used.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from . import candidates, config, modeling
from .validate import validate_document


def _report(name: str, ok: bool, detail: str = "") -> bool:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(': ' + detail) if detail else ''}")
    return ok


def _synthetic_leaf() -> np.ndarray:
    image = np.full((64, 64, 3), (122, 96, 58), dtype=np.uint8)
    image[:2, :, :] = (20, 20, 20)
    image[-2:, :, :] = (20, 20, 20)
    image[:, :2, :] = (20, 20, 20)
    image[:, -2:, :] = (20, 20, 20)
    image[8:56, 26:30] = (34, 138, 42)
    image[20:24, 30:48] = (38, 150, 48)
    image[36:40, 12:28] = (30, 128, 40)
    return image


def test_condition_contract() -> bool:
    lengths = {
        "F0_v3_control": 156,
        "F1_color_only": 102,
        "F2_texture_only": 36,
        "F3_shape_only": 18,
        "F4_no_color": 54,
        "F5_no_texture": 120,
        "F6_no_shape": 138,
        "F7_morph_v4": 164,
        "F8_masked_bg_v3": 156,
        "F9_select64_v3": 64,
        "F10_pca32_v3": 32,
        "F11_morph_select64_v4": 64,
    }
    ok = set(lengths) == set(config.CONDITION_IDS)
    for cid, length in lengths.items():
        condition = config.condition(cid)
        spec = config.transformed_feature_spec(condition)
        ok = ok and condition.model_input_length == length and spec["length"] == length
    return _report("all twelve condition feature lengths match the declared contract", ok)


def test_feature_builders() -> bool:
    image = _synthetic_leaf()
    v3 = candidates.extract_source(image, "v3")
    v4 = candidates.extract_source(image, "v4_morph")
    masked = candidates.extract_source(image, "v3_masked_bg")
    background = candidates.mask_background(image)
    lengths_ok = (
        v3.shape == (config.FEATURE_LENGTH,)
        and v4.shape == (config.V4_FEATURE_LENGTH,)
        and masked.shape == (config.MASKED_FEATURE_LENGTH,)
    )
    finite_ok = all(np.isfinite(array).all() for array in (v3, v4, masked))
    base_ok = np.array_equal(v4[: config.FEATURE_LENGTH], v3)
    masked_ok = np.any(background != image) and np.array_equal(
        candidates.extract_source(image, "v3_masked_bg"),
        candidates.extract_masked_v3(image),
    )
    morph_ok = np.array_equal(candidates.morph_extra(image), candidates.morph_extra(image))
    return _report(
        "v3/v4/masked builders are finite, deterministic, and keep the v3 base block",
        bool(lengths_ok and finite_ok and base_ok and masked_ok and morph_ok),
    )


def test_ablations() -> bool:
    image = _synthetic_leaf()
    v3 = candidates.extract_source(image, "v3")[None, :]
    checks = []
    for cid in ("F1_color_only", "F2_texture_only", "F3_shape_only", "F4_no_color", "F5_no_texture", "F6_no_shape"):
        condition = config.condition(cid)
        prepared = candidates.prepare_input(v3, condition)
        checks.append(prepared.shape[1] == condition.model_input_length)
        checks.append(np.array_equal(prepared[0], v3[0, list(condition.indices)]))
    return _report("group ablations select the declared v3 indices", all(checks))


def test_selector_probes() -> bool:
    rng = np.random.default_rng(config.SEED)
    x_train = rng.normal(size=(80, config.FEATURE_LENGTH))
    y_train = np.array(["a"] * 40 + ["b"] * 40)
    x_val = rng.normal(size=(20, config.FEATURE_LENGTH))
    y_val = np.array(["a"] * 10 + ["b"] * 10)
    results = []
    for cid in ("F9_select64_v3", "F10_pca32_v3"):
        condition = config.condition(cid)
        result = modeling.fit_and_evaluate(condition, x_train, y_train, x_val, y_val)
        probe = modeling.selector_train_only_probe(result, x_train, y_train, x_val)
        results.append(probe)
    return _report(
        "SelectKBest/PCA are fit on train only (fresh refit matches)",
        all(probe["passed"] for probe in results),
    )


def test_feature_specs() -> bool:
    ok = True
    for cid in config.CONDITION_IDS:
        spec = candidates.feature_spec(config.condition(cid))
        ok = ok and spec["length"] == spec["model_input_length"]
        ok = ok and spec["no_learned_representation"] is True
        ok = ok and spec["version"] == cid
        ok = ok and len(spec["indices"]) == spec["length"]
    return _report("feature specs declare length, indices, and no learned representation", ok)


def _minimal_metrics() -> dict[str, Any]:
    return {
        "accuracy": 0.5,
        "macro_f1": 0.4,
        "per_class": {"a": {"precision": 0.5, "recall": 0.5, "f1": 0.5, "support": 2}},
    }


def _minimal_record() -> dict[str, Any]:
    return {
        "schema_version": config.SCHEMA_VERSION,
        "experiment_id": "P4-F0_v3_control",
        "condition_id": "F0_v3_control",
        "phase": config.PHASE,
        "owner": config.OWNER,
        "date": "2026-11-19",
        "recorded_at": "t",
        "started_at": "t",
        "finished_at": "t",
        "run_id": "r",
        "commit": "abc",
        "data_root": "root",
        "manifest_sha256": "h",
        "split_fingerprint": "f",
        "seed": 42,
        "feature_version": "F0_v3_control",
        "feature_length": 156,
        "test_access_decision": config.TEST_ACCESS["decision"],
        "config": {},
        "changed_factor": "none",
        "control_id": config.CONTROL_ID,
        "command": "cmd",
        "environment": {},
        "counts": {},
        "copy_plan_summary": {},
        "validation_metrics": _minimal_metrics(),
        "train_metrics": _minimal_metrics(),
        "confusion_matrix_val": [[0]],
        "train_val_gap_macro_f1": 0.0,
        "feature_spec": {
            "version": "F0_v3_control",
            "source_version": "v3",
            "length": 156,
            "indices": list(range(156)),
            "transform": "identity",
            "model_input_length": 156,
            "no_learned_representation": True,
        },
        "feature_spec_path": "spec",
        "source_val_features_digest": "d1",
        "transformed_val_features_digest": "d2",
        "checks": {},
        "test_access": dict(config.TEST_ACCESS),
        "model_path": "m",
        "runtime": {"fit_seconds": 1.0, "elapsed_seconds": 1.0},
        "artifacts": {"model": "m", "metrics": "x", "run_record": "r", "feature_spec": "s"},
        "known_limitations": [],
        "status": "COMPLETE (pending review)",
        "recommended_next_action": "review",
    }


def _minimal_metrics_document() -> dict[str, Any]:
    record = _minimal_record()
    return {
        "schema_version": config.SCHEMA_VERSION,
        "experiment_id": record["experiment_id"],
        "condition_id": record["condition_id"],
        "phase": config.PHASE,
        "owner": config.OWNER,
        "date": record["date"],
        "started_at": "t",
        "finished_at": "t",
        "feature_version": record["feature_version"],
        "feature_length": 156,
        "feature_spec_path": "spec",
        "seed": 42,
        "best_params": config.BEST_PARAMS,
        "class_weight": None,
        "condition_config": {},
        "counts": {},
        "validation_metrics": _minimal_metrics(),
        "train_metrics": _minimal_metrics(),
        "confusion_matrix_val": [[0]],
        "labels": ["a"],
        "train_val_gap_macro_f1": 0.0,
        "feature_spec": record["feature_spec"],
        "source_val_features_digest": "d1",
        "transformed_val_features_digest": "d2",
        "environment": {},
        "test_access": dict(config.TEST_ACCESS),
        "status": "COMPLETE (pending review)",
        "known_limitations": [],
    }


def negative_schema_test() -> dict[str, Any]:
    valid_record = bool(validate_document(_minimal_record(), "run_record")["valid"])
    valid_metrics = bool(validate_document(_minimal_metrics_document(), "metrics")["valid"])
    bad_metrics = _minimal_record()
    bad_metrics["test_metrics"] = {"accuracy": 1.0}
    rejected_metrics = not validate_document(bad_metrics, "run_record")["valid"]
    bad_access = _minimal_record()
    bad_access["test_access"] = {"accessed": True, "decision": "locked"}
    rejected_access = not validate_document(bad_access, "run_record")["valid"]
    bad_status = _minimal_record()
    bad_status["status"] = "APPROVED"
    rejected_status = not validate_document(bad_status, "run_record")["valid"]
    bad_metric_doc = _minimal_metrics_document()
    bad_metric_doc["test_accuracy"] = 1.0
    rejected_metric_doc = not validate_document(bad_metric_doc, "metrics")["valid"]
    return {
        "valid_record_accepted": valid_record,
        "valid_metrics_accepted": valid_metrics,
        "test_metrics_rejected": rejected_metrics,
        "test_access_true_rejected": rejected_access,
        "approved_status_rejected": rejected_status,
        "test_metric_document_rejected": rejected_metric_doc,
        "passed": bool(
            valid_record
            and valid_metrics
            and rejected_metrics
            and rejected_access
            and rejected_status
            and rejected_metric_doc
        ),
    }


def test_schemas() -> bool:
    result = negative_schema_test()
    return _report("schemas accept valid artifacts and reject test/approval leakage", result["passed"])


def test_decision() -> bool:
    ok = config.DECISION_RECORD.startswith("D-014") and config.TEST_ACCESS["accessed"] is False
    return _report("D-014 authorization cited and test access false", ok)


def run_self_test() -> bool:
    results = [
        test_condition_contract(),
        test_feature_builders(),
        test_ablations(),
        test_selector_probes(),
        test_feature_specs(),
        test_schemas(),
        test_decision(),
    ]
    ok = all(results)
    print(f"[{'PASS' if ok else 'FAIL'}] phase 4 self-test overall")
    return ok

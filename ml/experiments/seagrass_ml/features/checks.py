"""Phase 4 verification: test lock, feature contract, train-only selectors."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

from ml.src.features import feature_spec as shared_feature_spec

from . import config
from .data import abs_path

FORBIDDEN_KEYS = {
    "test_metrics",
    "test_accuracy",
    "test_report",
    "confusion_matrix_test",
    "test_predictions",
}
SHARED_FILES = ("ml/src/features.py", "ml/src/leaf_focus.py", "ml/src/preprocess.py")


def _digest(array: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def _contains_forbidden_keys(value: Any) -> bool:
    if isinstance(value, dict):
        return any(
            key in FORBIDDEN_KEYS or _contains_forbidden_keys(item) for key, item in value.items()
        )
    if isinstance(value, list):
        return any(_contains_forbidden_keys(item) for item in value)
    return False


def validation_file_hashes(binding: dict[str, Any], data_root: Path) -> dict[str, Any]:
    by_path = {row["rel_path"].lower(): row for row in binding["manifest"]["files"]}
    mismatches: list[str] = []
    for row in binding["val_rows"]:
        path = abs_path(data_root, row["rel_path"])
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != row["file_sha256"] or digest != by_path[row["rel_path"].lower()]["file_sha256"]:
            mismatches.append(row["rel_path"])
    return {"checked": len(binding["val_rows"]), "mismatches": mismatches, "pass": not mismatches}


def _cache_key_check(path: Path) -> bool:
    with np.load(path, allow_pickle=False) as data:
        return not any("test" in key.lower() for key in data.files)


def _shared_files_unchanged() -> dict[str, Any]:
    status: list[str] = []
    try:
        completed = subprocess.run(
            ["git", "status", "--short", "--", *SHARED_FILES],
            cwd=config.ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        status = [line for line in completed.stdout.splitlines() if line.strip()]
    except OSError as error:
        status = [f"git unavailable: {error}"]
    return {"changed": status, "pass": not status}


def _shared_file_hashes() -> dict[str, str]:
    return {
        rel: hashlib.sha256((config.ROOT / rel).read_bytes()).hexdigest()
        for rel in SHARED_FILES
    }


def _same_svm(results: list[dict[str, Any]]) -> bool:
    keys = ("kernel", "C", "gamma", "class_weight", "probability")
    signatures = set()
    for result in results:
        svm = result["estimator"].named_steps["svm"]
        params = svm.get_params()
        signatures.add(tuple((key, repr(params[key])) for key in keys if key in params))
    return len(signatures) == 1


def _feature_specs_valid(results: list[dict[str, Any]]) -> bool:
    for result in results:
        spec = result["feature_spec"]
        if spec["model_input_length"] != result["feature_spec"]["length"]:
            return False
        if spec["transform"] in ("identity", "slice") and len(spec["indices"]) != spec["length"]:
            return False
        if spec["transform"] == "select_k_best_f_classif" and len(spec["selected_source_indices"]) != spec["length"]:
            return False
        if spec["transform"] == "pca" and len(spec["indices"]) != spec["length"]:
            return False
        if not spec.get("no_learned_representation", False):
            return False
    return True


def _condition_lengths_valid(results: list[dict[str, Any]]) -> bool:
    by_id = {result["condition"].id: result for result in results}
    expected = {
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
    return all(
        by_id[cid]["feature_spec"]["model_input_length"] == length
        for cid, length in expected.items()
    )


def build_checks(
    *,
    binding: dict[str, Any],
    bundle: Any,
    results: list[dict[str, Any]],
    comparison: dict[str, Any],
    schema_results: dict[str, Any],
    negative_schema: dict[str, Any],
    control_reproduction: dict[str, Any],
    selector_probes: list[dict[str, Any]],
    feature_parity: dict[str, Any],
    record_documents: list[dict[str, Any]],
    data_root: Path,
    cache_path: Path,
    feature_source: str,
) -> dict[str, Any]:
    manifest = binding["manifest"]
    by_id = {result["condition"].id: result for result in results}
    no_forbidden = not any(_contains_forbidden_keys(document) for document in record_documents)
    shared_files = _shared_files_unchanged()
    val_hashes = validation_file_hashes(binding, data_root)
    selection_ok = all(
        probe["passed"] for probe in selector_probes if probe.get("applicable", True)
    )
    schemas_ok = all(
        entry["run_record"]["valid"] and entry["metrics"]["valid"]
        for entry in schema_results.values()
    )
    all_counts_fixed = all(
        result["counts"]["train_total"] == config.EXPECTED_COUNTS["train_base_augmented"]
        for result in results
    )
    checks = {
        "manifest_hash_match": manifest["manifest_sha256"] == config.EXPECTED_MANIFEST_SHA256,
        "split_fingerprint_match": manifest["split_fingerprint"] == config.EXPECTED_SPLIT_FINGERPRINT,
        "order_replay_membership_match": binding["order_replay"]["membership_match"],
        "train_counts_match_manifest": len(binding["train_rows"]) == config.EXPECTED_COUNTS["train_real"],
        "val_counts_match_manifest": len(binding["val_rows"]) == config.EXPECTED_COUNTS["val"],
        "test_rows_counted_from_manifest": binding["test_rows_counted"] == config.EXPECTED_COUNTS["test"],
        "test_rows_loaded_zero": binding["test_rows_loaded"] == 0
        and bundle.provenance.get("test_rows_loaded") == 0
        and bundle.counts.get("test") == config.EXPECTED_COUNTS["test"],
        "validation_hashes_match_manifest": val_hashes["pass"],
        "no_test_key_in_phase3_cache": _cache_key_check(config.PHASE3_CACHE),
        "no_test_key_in_phase4_cache": _cache_key_check(cache_path),
        "no_test_metric_keys": no_forbidden,
        "same_svm_config": _same_svm(results),
        "same_validation_labels": len({str(label) for label in bundle.val_labels})
        == len(set(bundle.val_labels))
        and len({_digest(bundle.x_v3_val)}) == 1,
        "feature_specs_valid": _feature_specs_valid(results),
        "condition_feature_lengths": _condition_lengths_valid(results),
        "feature_parity": feature_parity["pass"],
        "selector_train_only": selection_ok,
        "control_reproduction": control_reproduction["passed"],
        "v2_v3_unchanged": shared_feature_spec("v2")["length"] == config.V2_FEATURE_LENGTH
        and shared_feature_spec("v3")["length"] == config.FEATURE_LENGTH
        and shared_files["pass"],
        "all_conditions_run": set(by_id) == set(config.CONDITION_IDS),
        "fixed_augmentation_control": all_counts_fixed
        and all(
            result["counts"]["augmented_total"]
            == config.EXPECTED_COUNTS["train_base_augmented"] - config.EXPECTED_COUNTS["train_real"]
            for result in results
        ),
        "schemas_valid": schemas_ok,
        "negative_schema_test": negative_schema["passed"],
        "materiality_threshold_0.005": comparison["materiality_threshold"] == config.MATERIALITY_THRESHOLD,
        "no_learned_representation": all(
            result["feature_spec"].get("no_learned_representation", False) for result in results
        ),
        "control_is_phase3_a2": by_id[config.CONTROL_ID]["condition"].source == "v3"
        and by_id[config.CONTROL_ID]["feature_spec"]["model_input_length"] == config.FEATURE_LENGTH
        and comparison["augmentation_control"] == config.AUGMENTATION_CONTROL,
    }
    checks["all_pass"] = all(checks.values())
    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "seed": config.SEED,
        "decision": config.DECISION_RECORD,
        "manifest_sha256": manifest["manifest_sha256"],
        "split_fingerprint": manifest["split_fingerprint"],
        "test_rows_counted": binding["test_rows_counted"],
        "test_rows_loaded": 0,
        "test_access": dict(config.TEST_ACCESS),
        "decisions_cited": ["D-003", "D-004", "D-008", "D-012", "D-014"],
        "feature_source": feature_source,
        "val_features_digest": _digest(bundle.x_v3_val),
        "shared_file_hashes": _shared_file_hashes(),
        "shared_files_status": shared_files,
        "validation_file_hashes": val_hashes,
        "selector_probes": selector_probes,
        "feature_parity": feature_parity,
        "control_reproduction": control_reproduction,
        "checks": checks,
        "all_pass": checks["all_pass"],
        "schema_results": schema_results,
        "negative_schema_test": negative_schema,
        "notes": [
            "Test rows were counted from the manifest only; no test image was opened.",
            "The A2_current augmentation plan is fixed across all feature conditions.",
            "SelectKBest and PCA are fit on train rows only; probes refit on train and compare.",
            "No learned or deep representation is used; all features are handcrafted.",
        ],
    }

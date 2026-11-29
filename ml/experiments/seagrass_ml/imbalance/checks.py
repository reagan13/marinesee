"""Build phase2_checks.json: reproducibility, isolation, determinism, schema."""

from __future__ import annotations

import hashlib
from typing import Any

import numpy as np

from ml.src.dataset_contract import TRAINABLE_SPECIES

from . import config
from .treatments import sample_indices
from .data import targeted_copy_plan


def _digest(array: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def build_checks(
    *,
    binding: dict[str, Any],
    bundle,
    results: dict[str, dict[str, Any]],
    comparison: dict[str, Any],
    schema_results: dict[str, Any],
    extra_checks: dict[str, Any] | None = None,
) -> dict[str, Any]:
    manifest = binding["manifest"]
    base_labels = list(bundle.train_labels) + list(bundle.base_extra_labels)
    sample_a, _ = sample_indices(list(base_labels))
    sample_b, _ = sample_indices(list(base_labels))
    determinism_sampling = np.array_equal(sample_a, sample_b)

    real_labels = list(bundle.train_labels)
    base_counts = bundle.counts.get("base_augmented_by_class", {})
    plan_a, per_class_a = targeted_copy_plan(real_labels, base_counts)
    plan_b, _ = targeted_copy_plan(real_labels, base_counts)
    determinism_targeted = plan_a == plan_b
    targeted_labels_match = [label for _, _, label in plan_a] == list(bundle.target_extra_labels)
    targeted_source_match = [int(i) for i, _, _ in plan_a] == list(bundle.target_extra_source)

    val_counts = {slug: 0 for slug in TRAINABLE_SPECIES}
    for label in bundle.val_labels:
        val_counts[label] = val_counts.get(label, 0) + 1
    val_rows_unchanged = val_counts == binding["val_by_class"]

    treatment_train_only = True
    shapes_ok = True
    for item in results.values():
        treatment = item["treatment"]
        if len(treatment.x) != sum(treatment.counts_after.values()):
            treatment_train_only = False
        if len(treatment.labels) != len(treatment.x):
            treatment_train_only = False
        if not set(treatment.labels).issubset(set(TRAINABLE_SPECIES)):
            treatment_train_only = False
        if treatment.x.shape[1] != config.FEATURE_LENGTH:
            shapes_ok = False

    params = {tuple(sorted(item["evaluation"]["params"].items())) for item in results.values()}
    same_svm_config = len(params) == 1

    records = {cid: item["record"] for cid, item in results.items()}
    no_test_keys = all(
        not any(key in record for key in ("test_metrics", "test_accuracy", "test_report", "confusion_matrix_test"))
        for record in records.values()
    )
    test_access_ok = all(
        record["test_access"]["accessed"] is False
        and record["test_access_decision"] == config.TEST_ACCESS["decision"]
        for record in records.values()
    )

    required = set(config.CONDITION_IDS)
    observed = set(results)
    all_conditions_run = required == observed
    schemas_valid = all(
        set(entry["schema_results"].keys()) == {"run_record", "metrics"}
        and all(result["valid"] for result in entry["schema_results"].values())
        for entry in schema_results.values()
    ) if schema_results else False

    checks = {
        "manifest_hash_match": manifest["manifest_sha256"] == config.EXPECTED_MANIFEST_SHA256,
        "split_fingerprint_match": manifest["split_fingerprint"] == config.EXPECTED_SPLIT_FINGERPRINT,
        "order_replay_membership_match": binding["order_replay"]["membership_match"],
        "train_counts_match_manifest": len(binding["train_rows"]) == manifest["counts"]["train"],
        "val_counts_match_manifest": len(binding["val_rows"]) == manifest["counts"]["val"],
        "test_rows_counted_from_manifest": binding["test_rows_counted"] == manifest["counts"]["test"],
        "test_rows_loaded_zero": binding["test_rows_loaded"] == 0,
        "val_rows_unchanged": val_rows_unchanged,
        "treatment_train_only": treatment_train_only,
        "feature_v3_length_156": bundle.feature_version == "v3" and shapes_ok,
        "determinism_sampling": determinism_sampling,
        "determinism_targeted_selection": determinism_targeted,
        "targeted_extra_labels_match_plan": targeted_labels_match,
        "targeted_extra_source_match_plan": targeted_source_match,
        "same_svm_config_except_studied_factor": same_svm_config,
        "no_test_metric_keys": no_test_keys,
        "test_access_locked": test_access_ok,
        "all_5_conditions_run": all_conditions_run,
        "materiality_threshold_0.005": comparison["materiality_threshold"] == config.MATERIALITY_THRESHOLD,
        "schemas_valid": bool(schemas_valid),
    }
    if extra_checks:
        checks.update(extra_checks)
    checks["all_pass"] = all(checks.values())
    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "seed": config.SEED,
        "manifest_sha256": manifest["manifest_sha256"],
        "split_fingerprint": manifest["split_fingerprint"],
        "test_rows_counted": binding["test_rows_counted"],
        "test_rows_loaded": binding["test_rows_loaded"],
        "data_root": binding["data_root"],
        "checks": checks,
        "all_pass": checks["all_pass"],
        "targeted_plan": per_class_a,
        "sampling_result_digest": _digest(sample_a.astype(np.int64)),
        "val_features_digest": _digest(bundle.x_val),
        "schema_results": schema_results,
        "notes": [
            "Test rows are counted from the manifest only; no test image is loaded.",
            "Treatments operate on cached train arrays only; validation is untouched.",
            "Ordering replay recovers Phase 1 train order; membership is asserted equal to the manifest.",
        ],
    }

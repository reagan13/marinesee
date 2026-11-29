"""Phase 3 verification: train-only, tracking, budgets, determinism, schemas."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from ml.src.augment import CURATED_KINDS
from ml.src.features import extract_vector

from . import config, policies
from .binding import abs_path
from .records import copy_plan_entries

FORBIDDEN_KEYS = {"test_metrics", "test_accuracy", "test_report", "confusion_matrix_test", "test_predictions"}


def _digest(array: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def _contains_forbidden_keys(value: Any) -> bool:
    if isinstance(value, dict):
        return any(key in FORBIDDEN_KEYS or _contains_forbidden_keys(item) for key, item in value.items())
    if isinstance(value, list):
        return any(_contains_forbidden_keys(item) for item in value)
    return False


def condition_checks(condition, bundle, info, plan, val_paths: set[str], test_paths: set[str]) -> dict[str, Any]:
    sources = [int(source) for source, _, _ in plan]
    kinds = [kind for _, kind, _ in plan]
    labels = [label for _, _, label in plan]
    source_labels = [bundle.train_labels[index] for index in sources]
    source_paths = [bundle.train_rel_paths[index].lower() for index in sources]
    from collections import Counter

    per_source = Counter(sources)
    family = set(condition.kinds)
    declared = {
        "A1_none": set(),
        "A2_current": set(),
        "A3_geometric": set(config.GEOMETRIC_KINDS),
        "A4_photometric": set(config.PHOTOMETRIC_KINDS),
        "A5_combined": set(config.GEOMETRIC_KINDS) | set(config.PHOTOMETRIC_KINDS),
        "A6_targeted": set(),
    }
    allowed = declared[condition.id] if condition.id not in ("A2_current", "A6_targeted") else None
    family_ok = True if allowed is None else set(kinds).issubset(allowed)
    if condition.id in ("A2_current", "A6_targeted"):
        family_ok = set(kinds).issubset(set(CURATED_KINDS))

    composition_ok = True
    if condition.id == "A5_combined":
        grouped: dict[int, list[str]] = {}
        for source, kind in zip(sources, kinds):
            grouped.setdefault(source, []).append(kind)
        for ordinal, group in enumerate(grouped.values()):
            n_geom = sum(kind in config.GEOMETRIC_KINDS for kind in group)
            n_photo = sum(kind in config.PHOTOMETRIC_KINDS for kind in group)
            composition_ok = composition_ok and policies._composition(len(group), ordinal) == (n_geom, n_photo)

    real = Counter(bundle.train_labels)
    achieved = Counter(labels)
    counts_ok = all(
        achieved.get(slug, 0) == min(info.requested.get(slug, 0), config.MAX_COPIES_PER_PHOTO * real.get(slug, 0))
        for slug in info.requested
    )
    return {
        "sources_in_train": all(0 <= index < len(bundle.train_labels) for index in sources),
        "labels_match_source": labels == source_labels,
        "no_source_in_val_or_test": not any(path in val_paths or path in test_paths for path in source_paths),
        "family_membership": family_ok,
        "no_hue_transform": not any("hue" in kind.lower() for kind in kinds),
        "max_copies_per_photo": all(count <= condition.max_copies for count in per_source.values()),
        "copy_budget": len(plan) <= info.budget,
        "requested_vs_achieved": counts_ok,
        "reachability_flags": len(info.reachable) == len(info.requested)
        and all(isinstance(value, bool) for value in info.reachable.values()),
        "combined_composition": composition_ok,
        "train_only_arrays": bundle.extras[condition.id].x.shape[0] == len(plan),
    }


def hue_stability_check(plans: dict[str, list], image_map: dict[int, np.ndarray]) -> dict[str, Any]:
    """Brightness copies must leave HSV hue unchanged (masked to colored pixels)."""
    from skimage.color import rgb2hsv

    worst = 0.0
    compared = 0
    for plan in plans.values():
        for source, kind, _ in plan:
            if kind not in config.PHOTOMETRIC_KINDS or source not in image_map:
                continue
            original = rgb2hsv(image_map[source].astype(np.float64) / 255.0)
            copy = rgb2hsv(
                policies.augment_copy(image_map[source], kind).astype(np.float64) / 255.0
            )
            mask = (original[:, :, 1] > 0.15) & (original[:, :, 2] > 0.15)
            if not mask.any():
                continue
            delta = np.abs(original[:, :, 0][mask] - copy[:, :, 0][mask])
            delta = np.minimum(delta, 1.0 - delta)
            worst = max(worst, float(np.max(delta)))
            compared += 1
    return {"copies_compared": compared, "max_hue_delta": worst, "pass": worst <= 0.05}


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


def _feature_sample_check(bundle, plans: dict[str, list], image_map: dict[int, np.ndarray]) -> bool:
    for condition_id, plan in plans.items():
        extra = bundle.extras[condition_id]
        for index in range(min(3, len(plan))):
            source, kind, _ = plan[index]
            if source not in image_map:
                return False
            fresh = extract_vector(
                policies.augment_copy(image_map[source], kind), version=config.FEATURE_VERSION
            )
            if not np.array_equal(np.asarray(fresh), extra.x[index]):
                return False
    return True


def build_checks(
    *,
    binding: dict[str, Any],
    bundle,
    plans: dict[str, list],
    condition_check_map: dict[str, dict[str, Any]],
    results: dict[str, dict[str, Any]],
    comparison: dict[str, Any],
    schema_results: dict[str, Any],
    negative_schema: dict[str, Any],
    a2_reproduction: dict[str, Any],
    data_root: Path,
    cache_path: Path,
    feature_source: str,
    image_map: dict[int, np.ndarray],
) -> dict[str, Any]:
    manifest = binding["manifest"]
    all_condition_checks = all(
        all(value for value in checks.values()) for checks in condition_check_map.values()
    )
    val_paths = {row["rel_path"].lower() for row in binding["val_rows"]}
    test_paths = {row["rel_path"].lower() for row in binding["test_rows"]}
    plan_paths = {
        bundle.train_rel_paths[int(source)].lower()
        for plan in plans.values()
        for source, _, _ in plan
    }
    no_test_in_plans = not (plan_paths & test_paths) and not (plan_paths & val_paths)
    params = {
        tuple(sorted((key, repr(value)) for key, value in item["evaluation"]["params"].items()))
        for item in results.values()
    }
    same_svm = len(params) == 1 and all(
        item["evaluation"]["model"].named_steps["svm"].class_weight is None
        and item["evaluation"]["model"].named_steps["svm"].probability in (False, "deprecated")
        for item in results.values()
    )
    val_features = {item["evaluation"]["val_features_digest"] for item in results.values()}
    val_labels = {item["evaluation"]["val_labels_digest"] for item in results.values()}
    shapes_ok = all(
        bundle.x_train_real.shape == (config.EXPECTED_COUNTS["train_real"], config.FEATURE_LENGTH)
        and bundle.x_val.shape == (config.EXPECTED_COUNTS["val"], config.FEATURE_LENGTH)
        and extra.x.shape[1] == config.FEATURE_LENGTH
        for extra in bundle.extras.values()
    )
    no_test_keys = all(
        not _contains_forbidden_keys(item["record"]) and not _contains_forbidden_keys(item["metrics"])
        for item in results.values()
    )
    checks = {
        "manifest_hash_match": manifest["manifest_sha256"] == config.EXPECTED_MANIFEST_SHA256,
        "split_fingerprint_match": manifest["split_fingerprint"] == config.EXPECTED_SPLIT_FINGERPRINT,
        "order_replay_membership_match": binding["order_replay"]["membership_match"],
        "train_counts_match_manifest": len(binding["train_rows"]) == manifest["counts"]["train"],
        "val_counts_match_manifest": len(binding["val_rows"]) == manifest["counts"]["val"],
        "test_rows_counted_from_manifest": binding["test_rows_counted"] == config.EXPECTED_COUNTS["test"],
        "test_rows_loaded_zero": binding["test_rows_loaded"] == 0 and bundle.provenance.get("test_rows_loaded") == 0,
        "validation_hashes_match_manifest": validation_file_hashes(binding, data_root)["pass"],
        "all_condition_checks_pass": all_condition_checks,
        "train_only_copies": no_test_in_plans,
        "no_test_key_in_cache": _cache_key_check(cache_path),
        "no_test_metric_keys": no_test_keys,
        "feature_v3_length_156": bundle.feature_version == "v3" and shapes_ok,
        "same_svm_config": same_svm,
        "same_validation_matrix": len(val_features) == 1 and len(val_labels) == 1,
        "determinism_plans": all(
            policies.plans_for_labels(bundle.train_labels)[cid][0] == plans[cid] for cid in config.CONDITION_IDS
        ),
        "determinism_features": _feature_sample_check(bundle, plans, image_map),
        "a2_shared_call_pass": bundle.provenance["a2_shared_call"]["pass"],
        "a2_cached_features_sample_match": bundle.provenance["a2_cached_features_sample_match"],
        "a2_reproduction_metrics": a2_reproduction["metrics_match"],
        "a2_reproduction_model_arrays": a2_reproduction["model_arrays_match"],
        "all_6_conditions_run": set(results) == set(config.CONDITION_IDS),
        "schemas_valid": all(
            result["valid"] for entry in schema_results.values() for result in entry["schema_results"].values()
        ),
        "negative_schema_test": negative_schema["passed"],
        "materiality_threshold_0.005": comparison["materiality_threshold"] == config.MATERIALITY_THRESHOLD,
        "a4_budget_no_confound": len(config.PHOTOMETRIC_FACTORS) >= config.MAX_COPIES_PER_PHOTO,
        "hue_unchanged_numeric": hue_stability_check(plans, image_map)["pass"],
    }
    checks["all_pass"] = all(checks.values())
    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "seed": config.SEED,
        "commit": config.EXPECTED_COMMIT,
        "manifest_sha256": manifest["manifest_sha256"],
        "split_fingerprint": manifest["split_fingerprint"],
        "test_rows_counted": binding["test_rows_counted"],
        "test_rows_loaded": 0,
        "test_access": dict(config.TEST_ACCESS),
        "decisions_cited": ["D-003", "D-004", "D-008", "D-012", "D-013"],
        "feature_source": feature_source,
        "val_features_digest": _digest(bundle.x_val),
        "hue_stability": hue_stability_check(plans, image_map),
        "validation_file_hashes": validation_file_hashes(binding, data_root),
        "checks": checks,
        "all_pass": checks["all_pass"],
        "condition_checks": condition_check_map,
        "schema_results": schema_results,
        "negative_schema_test": negative_schema,
        "notes": [
            "Test rows were counted from the manifest only; no test image was opened.",
            "Augmentation applies to train rows only; validation and test remain real.",
            "Ordering replay recovers Phase 1 train order; membership is asserted equal to the manifest.",
        ],
    }

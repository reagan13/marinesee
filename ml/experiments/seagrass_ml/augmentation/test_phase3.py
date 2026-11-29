"""Phase 3 self tests: scheduling, family rules, tracking, schemas, test lock.

No image file is opened here; synthetic arrays are used for transform checks.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np
from skimage.color import rgb2hsv

from ml.src.augment import augment_train

from . import config, policies
from .validate import validate_document


def _report(name: str, ok: bool, detail: str = "") -> bool:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(': ' + detail) if detail else ''}")
    return ok


def _synthetic_labels() -> list[str]:
    return (
        ["cymodocea_rotundata"] * 104
        + ["cymodocea_serrulata"] * 58
        + ["enhalus_acoroides"] * 280
        + ["halodule_pinifolia"] * 53
        + ["halodule_uninervis"] * 243
        + ["halophila_minor"] * 16
        + ["halophila_ovalis"] * 280
        + ["syringodium_isoetifolium"] * 108
    )


def test_stop_and_budgets() -> bool:
    labels = _synthetic_labels()
    plans = policies.plans_for_labels(labels)
    stop_ok = all(
        plans[cid][1].stop == 200 for cid in ("A2_current", "A3_geometric", "A4_photometric", "A5_combined")
    )
    budgets_ok = all(
        len(plan) <= info.budget and max(Counter(source for source, _, _ in plan).values(), default=0) <= 3
        for plan, info in plans.values()
    )
    a1_ok = len(plans[config.BASELINE_ID][0]) == 0
    return _report("dynamic stop=200, copy budget<=3/photo, A1 empty", stop_ok and budgets_ok and a1_ok)


def test_determinism() -> bool:
    labels = _synthetic_labels()
    first = policies.plans_for_labels(labels)
    second = policies.plans_for_labels(labels)
    same = all(first[cid][0] == second[cid][0] for cid in config.CONDITION_IDS)
    return _report("all six copy plans deterministic under seed 42", same)


def test_current_matches_shared_augmenter() -> bool:
    labels = _synthetic_labels()
    images = [np.full((16, 16, 3), index % 200 + 20, dtype=np.uint8) for index in range(len(labels))]
    out_images, out_labels = augment_train(images, labels, seed=config.SEED)
    plan, _ = policies.current_plan(labels)
    expected = [policies.augment_copy(images[source], kind) for source, kind, _ in plan]
    matches = len(out_images) - len(images) == len(plan) and all(
        np.array_equal(left, right) for left, right in zip(out_images[len(images) :], expected)
    )
    return _report("A2 plan exactly reproduces augment_train copies", matches and out_labels[len(labels):] == [label for _, _, label in plan])


def test_family_rules() -> bool:
    labels = _synthetic_labels()
    geo = {kind for _, kind, _ in policies.family_plan(labels, config.GEOMETRIC_KINDS)[0]}
    photo = {kind for _, kind, _ in policies.family_plan(labels, config.PHOTOMETRIC_KINDS)[0]}
    family_ok = geo.issubset(set(config.GEOMETRIC_KINDS)) and photo.issubset(set(config.PHOTOMETRIC_KINDS))
    hue_ok = not any("hue" in kind for kind in geo | photo)
    image = np.full((32, 32, 3), 90, dtype=np.uint8)
    image[10:22, 10:22] = (20, 120, 40)
    original_hue = rgb2hsv(image / 255.0)[:, :, 0]
    copy = policies.brightness(image, 0.94)
    new_hue = rgb2hsv(copy / 255.0)[:, :, 0]
    delta = np.abs(original_hue - new_hue)
    delta = np.minimum(delta, 1.0 - delta)
    numeric_hue = float(np.max(delta)) <= 0.05
    return _report("geometric/photometric membership and hue unchanged", family_ok and hue_ok and numeric_hue)


def test_composition() -> bool:
    labels = _synthetic_labels()
    plan, _ = policies.combined_plan(labels)
    grouped: dict[int, list[str]] = {}
    for source, kind, _ in plan:
        grouped.setdefault(source, []).append(kind)
    ok = True
    for ordinal, group in enumerate(grouped.values()):
        n_geom = sum(kind in config.GEOMETRIC_KINDS for kind in group)
        n_photo = sum(kind in config.PHOTOMETRIC_KINDS for kind in group)
        ok = ok and policies._composition(len(group), ordinal) == (n_geom, n_photo)
    return _report("A5 combined copies follow the declared 2:1 rule", ok, f"sources={len(grouped)}")


def test_targeted() -> bool:
    labels = _synthetic_labels()
    plan, info = policies.targeted_plan(labels)
    strong = set(labels) - set(config.WEAK_CLASSES)
    weak_only = all(label in config.WEAK_CLASSES for _, _, label in plan)
    reachable_ok = info.reachable["halodule_uninervis"] and not info.reachable["cymodocea_serrulata"]
    count_ok = all(value <= 3 * labels.count(slug) for slug, value in info.achieved.items())
    return _report("A6 weak-only, strong classes real, reachability reported", weak_only and reachable_ok and count_ok and bool(strong))


def _minimal_record() -> dict:
    return {
        "schema_version": config.SCHEMA_VERSION,
        "experiment_id": "P3-A1_none",
        "condition_id": "A1_none",
        "phase": config.PHASE,
        "owner": config.OWNER,
        "date": "2026-11-19",
        "recorded_at": "t", "started_at": "t", "finished_at": "t", "run_id": "r",
        "commit": "abc", "data_root": "root", "manifest_sha256": "h", "split_fingerprint": "f",
        "seed": 42, "feature_version": "v3", "feature_length": 156,
        "test_access_decision": config.TEST_ACCESS["decision"],
        "config": {
            "condition": {}, "best_params": {}, "class_weight": None, "image_size": 256,
            "copy_budget": 3426, "seed": 42, "families": {}, "tuning_metric": "val_macro_f1", "probability": False,
        },
        "changed_factor": "none", "control_id": config.CONTROL_ID, "command": "cmd", "environment": {},
        "counts": {}, "copy_plan_summary": {}, "validation_metrics": _metrics(),
        "train_metrics": _metrics(), "confusion_matrix_val": [[0]], "train_val_gap_macro_f1": 0.0,
        "checks": {}, "test_access": dict(config.TEST_ACCESS), "model_path": "m",
        "runtime": {"fit_seconds": 1.0, "elapsed_seconds": 1.0},
        "artifacts": {"model": "m", "metrics": "x", "run_record": "r", "val_confusion_matrix": "c", "copy_plan": "p"},
        "known_limitations": [], "status": "COMPLETE (pending review)", "recommended_next_action": "review",
    }


def _metrics() -> dict:
    return {
        "accuracy": 0.5,
        "macro_f1": 0.4,
        "per_class": {slug: {"precision": 0.0, "recall": 0.0, "f1": 0.0, "support": 0} for slug in config.CONDITION_IDS[:1]},
    }


def negative_schema_test() -> dict[str, Any]:
    valid = validate_document(_minimal_record(), "run_record")["valid"]
    bad_metrics = dict(_minimal_record())
    bad_metrics["test_metrics"] = {"accuracy": 1.0}
    rejected_metrics = not validate_document(bad_metrics, "run_record")["valid"]
    bad_access = _minimal_record()
    bad_access["test_access"] = {"accessed": True, "decision": "locked (D-012/D-013)"}
    rejected_access = not validate_document(bad_access, "run_record")["valid"]
    bad_status = _minimal_record()
    bad_status["status"] = "APPROVED"
    rejected_status = not validate_document(bad_status, "run_record")["valid"]
    return {
        "valid_record_accepted": valid,
        "test_metrics_rejected": rejected_metrics,
        "test_access_true_rejected": rejected_access,
        "approved_status_rejected": rejected_status,
        "passed": bool(valid and rejected_metrics and rejected_access and rejected_status),
    }


def test_schemas() -> bool:
    result = negative_schema_test()
    return _report("schemas accept valid records and reject test metrics/access/approval", result["passed"])


def run_self_test() -> bool:
    results = [
        test_stop_and_budgets(),
        test_determinism(),
        test_current_matches_shared_augmenter(),
        test_family_rules(),
        test_composition(),
        test_targeted(),
        test_schemas(),
    ]
    ok = all(results)
    print(f"[{'PASS' if ok else 'FAIL'}] phase 3 self-test overall")
    return ok

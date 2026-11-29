"""Phase 2 self tests: formula, determinism, coverage, schema guards.

No images are loaded and no test row is touched. Run with:
  python -m ml.experiments.seagrass_ml.imbalance.run_phase2 --self-test
"""

from __future__ import annotations

import math

import numpy as np

from ml.src.dataset_contract import TRAINABLE_SPECIES

from . import config
from .data import targeted_copy_plan
from .treatments import sample_indices, sqrt_class_weights
from .validate import validate_document


def _report(name: str, ok: bool, detail: str = "") -> bool:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(': ' + detail) if detail else ''}")
    return ok


def test_sqrt_weights() -> bool:
    counts = {"cymodocea_rotundata": 104, "enhalus_acoroides": 280, "halophila_minor": 16}
    result = sqrt_class_weights(counts)
    n = sum(counts.values())
    k = len(counts)
    raw = {slug: n / (k * math.sqrt(value)) for slug, value in counts.items()}
    mean_raw = sum(raw.values()) / k
    expected = {slug: value / mean_raw for slug, value in raw.items()}
    formula_ok = all(math.isclose(result["normalized"][s], expected[s], rel_tol=1e-12) for s in counts)
    mean_ok = math.isclose(sum(result["normalized"].values()) / k, 1.0, rel_tol=1e-12)
    return _report("sqrt_class_weights formula and mean=1", formula_ok and mean_ok)


def test_sampling() -> bool:
    labels = (
        [TRAINABLE_SPECIES[0]] * 7
        + [TRAINABLE_SPECIES[1]] * 2
        + [slug for slug in TRAINABLE_SPECIES[2:] for _ in range(3)]
    )
    first, details = sample_indices(labels, target=5, seed=42)
    second, _ = sample_indices(labels, target=5, seed=42)
    deterministic = np.array_equal(first, second)
    in_range = bool(np.all((first >= 0) & (first < len(labels))))
    counts = {slug: int((np.array([labels[i] for i in first]) == slug).sum()) for slug in set(labels)}
    coverage = all(value == 5 for value in counts.values())
    no_pixels = details["images_augmented"] == 0
    return _report(
        "sampling deterministic, in-range, exact target, no augmentation",
        deterministic and in_range and coverage and no_pixels,
        f"counts={counts}",
    )


def test_targeted() -> bool:
    labels = ["a", "b", "a", "a", "b"]
    base = {"a": 4, "b": 10}
    plan1, per1 = targeted_copy_plan(
        labels, base, target_classes=("a", "b"), target_per_class=10, max_extra=3, seed=42
    )
    plan2, _ = targeted_copy_plan(
        labels, base, target_classes=("a", "b"), target_per_class=10, max_extra=3, seed=42
    )
    deterministic = plan1 == plan2
    a_plan = [item for item in plan1 if item[2] == "a"]
    from collections import Counter

    per_source = Counter(item[0] for item in a_plan)
    max_ok = all(count <= 3 for count in per_source.values())
    coverage_ok = per1["a"]["extra"] == 6 and per1["a"]["achieved_total"] == 10 and per1["a"]["reachable"]
    b_ok = per1["b"]["extra"] == 0
    unreachable, per_unreach = targeted_copy_plan(
        ["c"], {"c": 0}, target_classes=("c",), target_per_class=10, max_extra=3, seed=42
    )
    cap_ok = len(unreachable) == 3 and per_unreach["c"]["reachable"] is False
    return _report(
        "targeted plan deterministic, <=3/photo, fills target, caps unreachable",
        deterministic and max_ok and coverage_ok and b_ok and cap_ok,
        f"a_extra={per1['a']['extra']} per_source={dict(per_source)}",
    )


def _minimal_metrics() -> dict:
    return {
        "accuracy": 0.5,
        "macro_f1": 0.4,
        "per_class": {
            slug: {"precision": 0.0, "recall": 0.0, "f1": 0.0, "support": 0}
            for slug in config.CONDITION_IDS  # any string keys; schema only needs shape
        },
    }


def _minimal_record() -> dict:
    return {
        "schema_version": config.SCHEMA_VERSION,
        "experiment_id": "P2-C1_control_none",
        "condition_id": "C1_control_none",
        "phase": config.PHASE,
        "owner": config.OWNER,
        "date": "2026-11-19",
        "recorded_at": "2026-11-19T00:00:00Z",
        "started_at": "2026-11-19T00:00:00Z",
        "finished_at": "2026-11-19T00:00:00Z",
        "run_id": "run",
        "commit": "abc",
        "data_root": "root",
        "manifest_sha256": "hash",
        "split_fingerprint": "fp",
        "seed": 42,
        "feature_version": "v3",
        "feature_length": 156,
        "test_access_decision": config.TEST_ACCESS["decision"],
        "config": {
            "best_params": {"kernel": "rbf", "C": 100.0, "gamma": 0.01},
            "max_per_class": 400,
            "variant": "all",
            "image_size": 256,
            "tuning_metric": "val_macro_f1",
            "augment": {},
            "imbalance_treatment": {},
        },
        "changed_factor": "none",
        "control_id": config.CONTROL_ID,
        "command": "cmd",
        "environment": {
            "python": "3.12", "platform": "win", "numpy": "2", "sklearn": "1",
            "skimage": "0", "scipy": "1", "PIL": "12", "joblib": "1", "tqdm": "4",
        },
        "counts": {
            "listed": 1, "kept_after_dedup": 1, "duplicates_dropped": 0,
            "after_cap": 1, "train": 1, "val": 1, "test": 1,
        },
        "real_vs_treated_train_counts": {
            "real": 1, "base_augmented": 1, "extra": 0, "treated_total": 1, "treated_by_class": {},
        },
        "validation_metrics": _minimal_metrics(),
        "train_metrics": _minimal_metrics(),
        "confusion_matrix_val": [[0]],
        "test_access": dict(config.TEST_ACCESS),
        "runtime": {"fit_seconds": 1.0, "elapsed_seconds": 1.0},
        "artifacts": {"model": "m", "metrics": "x", "run_record": "r", "val_confusion_matrix": "c"},
        "known_limitations": [],
        "acceptance_status": "PENDING_REVIEW",
        "recommended_next_action": "review",
    }


def test_schemas() -> bool:
    record = _minimal_record()
    record_result = validate_document(record, "run_record")
    ok_record = record_result["valid"]
    errors = record_result["errors"]
    bad = dict(record)
    bad["test_metrics"] = {"accuracy": 1.0}
    rejected = validate_document(bad, "run_record")["valid"]
    metrics_ok = validate_document(
        {
            "schema_version": config.SCHEMA_VERSION,
            "condition_id": "C1_control_none",
            "experiment_id": "P2-C1_control_none",
            "phase": config.PHASE,
            "owner": config.OWNER,
            "date": "2026-11-19",
            "started_at": "t", "finished_at": "t",
            "feature_version": "v3", "feature_length": 156, "seed": 42,
            "best_params": {"kernel": "rbf", "C": 100.0, "gamma": 0.01},
            "class_weight": None,
            "imbalance_treatment": {},
            "counts_before": {}, "counts_after": {},
            "train_metrics": _minimal_metrics(),
            "validation_metrics": _minimal_metrics(),
            "confusion_matrix_val": [[0]],
            "train_val_gap_macro_f1": 0.0,
            "fit_seconds": 1.0,
            "test_access": dict(config.TEST_ACCESS),
        },
        "metrics",
    )["valid"]
    return _report(
        "schemas accept valid records and reject test metrics",
        ok_record and not rejected and metrics_ok,
        f"record_errors={errors}",
    )


def run_self_test() -> bool:
    results = [
        test_sqrt_weights(),
        test_sampling(),
        test_targeted(),
        test_schemas(),
    ]
    ok = all(results)
    print(f"[{'PASS' if ok else 'FAIL'}] phase 2 self-test overall")
    return ok

"""Fast Phase 5 self-tests that do not read images or fit a full search."""

from __future__ import annotations

import numpy as np

from . import config, metrics, modeling, records, validate


def _row(
    candidate_id: str,
    *,
    f1: float,
    accuracy: float,
    C: float,
    gap: float = 0.5,
    order: int = 0,
    kernel: str = "rbf",
    class_weight: str | None = None,
) -> dict:
    return {
        "candidate_id": candidate_id,
        "family": "test",
        "changed_factor": "test",
        "kernel": kernel,
        "C": C,
        "gamma": 0.01,
        "class_weight": class_weight,
        "control": candidate_id == config.CONTROL_ID,
        "order": order,
        "train_accuracy": 1.0,
        "train_macro_f1": min(1.0, f1 + gap),
        "val_accuracy": accuracy,
        "val_macro_f1": f1,
        "gap_macro_f1": gap,
        "fit_seconds": 0.1,
        "val_predictions_digest": "x",
        "status": "COMPLETE (pending review)",
    }


def run_self_test() -> bool:
    tests: list[tuple[str, object]] = []

    def check(name: str, condition: bool) -> None:
        tests.append((name, bool(condition)))

    candidates = config.CANDIDATES
    check("candidate_count", len(candidates) == 65)
    check("candidate_ids_unique", len({item.id for item in candidates}) == len(candidates))
    check("control_first", candidates[0].id == config.CONTROL_ID and candidates[0].control)

    rows = [
        _row("A", f1=0.50, accuracy=0.60, C=100, order=0),
        _row("B", f1=0.50, accuracy=0.60, C=10, order=1),
        _row("C", f1=0.51, accuracy=0.55, C=100, order=2),
    ]
    check("select_best_metric_then_smaller_C", modeling.select_best(rows)["candidate_id"] == "C")
    check(
        "smaller_C_tie_break",
        modeling.select_best(
            [
                _row("A", f1=0.50, accuracy=0.60, C=100, order=0),
                _row("B", f1=0.50, accuracy=0.60, C=10, order=1),
            ]
        )["candidate_id"]
        == "B",
    )

    control = _row(config.CONTROL_ID, f1=0.474, accuracy=0.538, C=100)
    winner = _row("W", f1=0.480, accuracy=0.540, C=100, gap=0.51)
    comparison = modeling.comparison_document([control, winner], control, winner)
    check("materiality_promotes", comparison["promote"] and comparison["materially_better"])

    unstable = _row("U", f1=0.480, accuracy=0.540, C=100, gap=0.70)
    comparison_unstable = modeling.comparison_document([control, unstable], control, unstable)
    check("gap_guard_blocks_promotion", not comparison_unstable["promote"])

    y_true = np.asarray(["a", "a", "b", "b"], dtype=str)
    y_pred = np.asarray(["a", "b", "b", "b"], dtype=str)
    doc = metrics.metric_document(y_true, y_pred)
    check("metrics_shape", 0.75 <= doc["accuracy"] <= 0.7500001 and 0.0 <= doc["macro_f1"] <= 1.0)

    threshold = metrics.threshold_document(
        np.asarray([0.9, 0.8, 0.2]), np.asarray([True, True, False])
    )
    check("threshold_validation_rule", threshold["retake_threshold"] > 0.2)

    check("schema_exists", bool(validate.load_schema("run_record")) and bool(validate.load_schema("metrics")))
    check("feature_spec_length", records.FEATURE_SPEC["length"] == config.FEATURE_LENGTH)
    check("search_space_declared", config.search_space_document()["candidate_count"] == 65)

    failed = [name for name, passed in tests if not passed]
    for name, passed in tests:
        print(f"{'PASS' if passed else 'FAIL'} {name}")
    return not failed


def negative_schema_test(run_record: dict) -> dict:
    document = dict(run_record)
    document["test_accuracy"] = 0.99
    result = validate.validate_document(document, "run_record")
    return {"rejected": not result["valid"], "errors": result["errors"][:3]}

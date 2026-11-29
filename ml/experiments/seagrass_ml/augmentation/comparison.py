"""Validation-only comparison of the six Phase 3 conditions."""

from __future__ import annotations

from typing import Any

from ml.src.dataset_contract import TRAINABLE_SPECIES

from . import config


def build_comparison(results: dict[str, dict[str, Any]], a2_reproduction: dict[str, Any]) -> dict[str, Any]:
    a1 = results[config.BASELINE_ID]["metrics"]["validation_metrics"]
    a2 = results[config.CONTROL_ID]["metrics"]["validation_metrics"]
    rows: dict[str, Any] = {}
    for condition_id, item in results.items():
        val = item["metrics"]["validation_metrics"]
        delta_a1 = val["macro_f1"] - a1["macro_f1"]
        delta_a2 = val["macro_f1"] - a2["macro_f1"]
        rows[condition_id] = {
            "condition_id": condition_id,
            "family": item["condition"].family,
            "changed_factor": item["condition"].changed_factor,
            "val_accuracy": val["accuracy"],
            "val_macro_f1": val["macro_f1"],
            "delta_vs_a1_macro_f1": delta_a1,
            "delta_vs_a2_macro_f1": delta_a2,
            "delta_vs_a1_accuracy": val["accuracy"] - a1["accuracy"],
            "delta_vs_a2_accuracy": val["accuracy"] - a2["accuracy"],
            "train_macro_f1": item["metrics"]["train_metrics"]["macro_f1"],
            "train_val_gap_macro_f1": item["evaluation"]["train_val_gap_macro_f1"],
            "augmented_copies": int(sum(item["metrics"]["counts"]["augmented_by_class"].values())),
            "train_total": item["metrics"]["counts"]["train_total"],
            "fit_seconds": item["evaluation"]["fit_seconds"],
            "per_class_f1": {
                slug: val["per_class"][slug]["f1"] for slug in TRAINABLE_SPECIES
            },
            "per_class_support": {
                slug: val["per_class"][slug]["support"] for slug in TRAINABLE_SPECIES
            },
            "materiality_pass_vs_a2": delta_a2 >= config.MATERIALITY_THRESHOLD,
        }

    winner_id = max(
        rows,
        key=lambda cid: (
            rows[cid]["val_macro_f1"],
            rows[cid]["val_accuracy"],
            cid == config.CONTROL_ID,
        ),
    )
    winner_delta = rows[winner_id]["delta_vs_a2_macro_f1"]
    promote = winner_id != config.CONTROL_ID and winner_delta >= config.MATERIALITY_THRESHOLD
    near_threshold = any(
        abs(row["delta_vs_a2_macro_f1"] - config.MATERIALITY_THRESHOLD) <= 0.002
        for row in rows.values()
    )
    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "baseline_id": config.BASELINE_ID,
        "control_id": config.CONTROL_ID,
        "materiality_threshold": config.MATERIALITY_THRESHOLD,
        "materiality_source": config.MATERIALITY_DECISION,
        "near_threshold": near_threshold,
        "a2_reproduction": a2_reproduction,
        "winner": winner_id,
        "winner_delta_vs_a2_macro_f1": winner_delta,
        "winner_delta_vs_a1_macro_f1": rows[winner_id]["delta_vs_a1_macro_f1"],
        "promote": promote,
        "no_improvement": not promote,
        "recommendation": (
            f"promote {winner_id}" if promote else "no improvement (no non-control condition beats A2_current by +0.005)"
        ),
        "conditions": rows,
    }

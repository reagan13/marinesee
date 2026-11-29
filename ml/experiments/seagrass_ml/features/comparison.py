"""Phase 4 comparison against the F0_v3_control feature control."""

from __future__ import annotations

from typing import Any

from . import config


def build_comparison(results: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {result["condition"].id: result for result in results}
    control = by_id[config.CONTROL_ID]
    control_f1 = float(control["validation_metrics"]["macro_f1"])
    control_acc = float(control["validation_metrics"]["accuracy"])

    rows: dict[str, Any] = {}
    for result in results:
        condition = result["condition"]
        row = {
            "condition_id": condition.id,
            "family": condition.family,
            "changed_factor": condition.changed_factor,
            "source": condition.source,
            "transform": condition.transform,
            "feature_version": condition.feature_version,
            "feature_length": int(result["feature_spec"]["model_input_length"]),
            "val_accuracy": float(result["validation_metrics"]["accuracy"]),
            "val_macro_f1": float(result["validation_metrics"]["macro_f1"]),
            "train_macro_f1": float(result["train_metrics"]["macro_f1"]),
            "train_val_gap_macro_f1": float(
                result["train_metrics"]["macro_f1"] - result["validation_metrics"]["macro_f1"]
            ),
            "delta_vs_control_macro_f1": float(
                result["validation_metrics"]["macro_f1"] - control_f1
            ),
            "delta_vs_control_accuracy": float(
                result["validation_metrics"]["accuracy"] - control_acc
            ),
            "fit_seconds": float(result["fit_seconds"]),
            "per_class_f1": {
                label: float(values["f1"])
                for label, values in result["validation_metrics"]["per_class"].items()
            },
            "delta_per_class_f1": {
                label: float(values["f1"])
                - float(control["validation_metrics"]["per_class"][label]["f1"])
                for label, values in result["validation_metrics"]["per_class"].items()
            },
        }
        if "selected_source_indices" in result["feature_spec"]:
            row["selected_source_indices"] = result["feature_spec"]["selected_source_indices"]
        if "explained_variance_total" in result["feature_spec"]:
            row["explained_variance_total"] = result["feature_spec"]["explained_variance_total"]
        rows[condition.id] = row

    alternatives = {cid: row for cid, row in rows.items() if cid != config.CONTROL_ID}
    best_id = max(alternatives, key=lambda cid: alternatives[cid]["val_macro_f1"])
    best = alternatives[best_id]
    improves = bool(
        best["delta_vs_control_macro_f1"] >= config.MATERIALITY_THRESHOLD
        and best["val_macro_f1"] > control_f1
    )
    winner = best_id if improves else config.CONTROL_ID
    winner_row = rows[winner]
    no_improvement = not improves
    if improves:
        recommendation = (
            f"Promote {winner} for Phase 5 comparison: validation macro F1 "
            f"{winner_row['val_macro_f1']:.6f} vs control {control_f1:.6f} "
            f"(delta {winner_row['delta_vs_control_macro_f1']:+.6f}, "
            f"threshold {config.MATERIALITY_THRESHOLD:+.3f})."
        )
    else:
        recommendation = (
            f"Keep {config.CONTROL_ID} for Phase 5: no candidate reaches the "
            f"+{config.MATERIALITY_THRESHOLD:.3f} validation macro-F1 threshold. "
            f"Best alternative {best_id} delta {best['delta_vs_control_macro_f1']:+.6f}."
        )
    return {
        "phase": config.PHASE,
        "control_id": config.CONTROL_ID,
        "augmentation_control": config.AUGMENTATION_CONTROL,
        "materiality_threshold": config.MATERIALITY_THRESHOLD,
        "materiality_decision": config.MATERIALITY_DECISION,
        "control_val_accuracy": control_acc,
        "control_val_macro_f1": control_f1,
        "best_alternative_id": best_id,
        "best_alternative_delta_macro_f1": best["delta_vs_control_macro_f1"],
        "winner": winner,
        "winner_val_accuracy": winner_row["val_accuracy"],
        "winner_val_macro_f1": winner_row["val_macro_f1"],
        "promote": improves,
        "no_improvement": no_improvement,
        "recommendation": recommendation,
        "conditions": rows,
    }

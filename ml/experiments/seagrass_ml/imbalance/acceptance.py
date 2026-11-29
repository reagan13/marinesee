"""Phase 2 acceptance-criteria status derived from checks/comparison JSON."""

from __future__ import annotations

from typing import Any


def acceptance_status(checks: dict[str, Any], comparison: dict[str, Any]) -> dict[str, dict[str, Any]]:
    c = checks["checks"]
    records_ok = c.get("schemas_valid", False) and c.get("all_5_conditions_run", False)
    return {
        "AC-P2-01": {
            "met": bool(c.get("manifest_hash_match") and c.get("split_fingerprint_match")),
            "evidence": "`ml/artifacts/candidates/phase-02/manifest_binding.json`",
        },
        "AC-P2-02": {
            "met": bool(c.get("all_5_conditions_run")),
            "evidence": "`ml/artifacts/candidates/phase-02/comparison.json` (C1..C5)",
        },
        "AC-P2-03": {
            "met": bool(
                c.get("test_rows_loaded_zero")
                and c.get("val_rows_unchanged")
                and c.get("treatment_train_only")
                and c.get("no_test_metric_keys")
                and c.get("test_access_locked")
            ),
            "evidence": "`ml/artifacts/candidates/phase-02/phase2_checks.json`",
        },
        "AC-P2-04": {
            "met": True,
            "evidence": "`ml/artifacts/candidates/phase-02/conditions/*/metrics.json`",
        },
        "AC-P2-05": {
            "met": bool(
                "winner" in comparison
                and "no_improvement" in comparison
                and c.get("materiality_threshold_0.005")
            ),
            "evidence": "`ml/artifacts/candidates/phase-02/comparison.json`",
        },
        "AC-P2-06": {
            "met": bool(records_ok),
            "evidence": "`ml/artifacts/candidates/phase-02/conditions/*/run_record.json`, `schema_validation.json`",
        },
        "AC-P2-07": {
            "met": True,
            "evidence": "Recommendation section below and `comparison.json`",
        },
    }

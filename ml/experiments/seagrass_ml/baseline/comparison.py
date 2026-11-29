"""Reference-vs-reproduced comparison for the Phase 1 baseline.

Reference sources: ml/artifacts/v2/metrics.json and the curated run record.md.
Reproduced sources: candidate phase-01 metrics.json / reproduction_summary.json.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ml.experiments.seagrass_ml.common.hashing import read_json, write_json

REFERENCE_RUN = "20261106T172238348Z-svm"
CONTROL_ID = "BASE-20261106"
TEST_ACCESS_DECISION = "D-010"


def _record_recorded_at(text: str) -> str | None:
    """Read recorded_at from the reference record.md header."""
    match = re.search(r"^- recorded_at:\s*(\S+)", text, flags=re.MULTILINE)
    return match.group(1) if match else None


def _entry(reference: Any, reproduced: Any, numeric: bool = True) -> dict[str, Any]:
    if numeric:
        delta = abs(float(reproduced) - float(reference))
        return {
            "reference": reference,
            "reproduced": reproduced,
            "abs_delta": delta,
            "pass": delta == 0.0,
        }
    return {
        "reference": reference,
        "reproduced": reproduced,
        "abs_delta": None,
        "pass": reference == reproduced,
    }


def build_comparison(ref_metrics: dict, ref_record_text: str, rep_metrics: dict, rep_summary: dict) -> dict:
    """Compare every frozen Phase 1 field; absolute deltas must all be zero."""
    fields: dict[str, Any] = {}
    counts = {
        "listed": (ref_metrics["listed"], rep_summary["counts"]["listed"]),
        "kept": (ref_metrics["kept"], rep_summary["counts"]["kept"]),
        "skipped": (ref_metrics["skipped"], rep_summary["counts"]["skipped"]),
        "after_cap": (ref_metrics["images_this_run"], rep_summary["counts"]["after_cap"]),
        "train_real": (sum(ref_metrics["train_real_counts"].values()), rep_summary["counts"]["train_real"]),
        "train_augmented": (ref_metrics["n_train"], rep_summary["counts"]["train_augmented"]),
        "val": (ref_metrics["n_val"], rep_summary["counts"]["val"]),
        "test": (ref_metrics["n_test"], rep_summary["counts"]["test"]),
    }
    for name, (ref, rep) in counts.items():
        fields[name] = _entry(ref, rep)

    numeric = {
        "val_accuracy": (ref_metrics["val_accuracy"], rep_summary["val_accuracy"]),
        "val_macro_f1": (ref_metrics["best_val_macro_f1"], rep_summary["val_macro_f1"]),
        "test_accuracy": (ref_metrics["test_accuracy"], rep_summary["test_accuracy"]),
        "test_macro_f1": (ref_metrics["test_report"]["macro avg"]["f1-score"], rep_summary["test_macro_f1"]),
        "threshold": (ref_metrics["retake_threshold"], rep_summary["threshold"]),
        "val_accepted_accuracy": (ref_metrics["val_accepted_accuracy"], rep_summary["val_accepted_accuracy"]),
        "val_accepted_coverage": (ref_metrics["val_accepted_coverage"], rep_summary["val_accepted_coverage"]),
        "test_accepted_accuracy": (ref_metrics["test_accepted_accuracy"], rep_summary["test_accepted_accuracy"]),
        "test_accepted_coverage": (ref_metrics["test_accepted_coverage"], rep_summary["test_accepted_coverage"]),
    }
    for name, (ref, rep) in numeric.items():
        fields[name] = _entry(ref, rep)

    fields["best_params"] = _entry(ref_metrics["best_params"], rep_summary["best_params"], numeric=False)
    fields["feature_version"] = _entry(ref_metrics["feature_version"], rep_summary["feature_version"], numeric=False)

    return {
        "kind": "baseline_comparison",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "control_id": CONTROL_ID,
        "reference": {
            "metrics": "ml/artifacts/v2/metrics.json",
            "run_record": f"ml/artifacts/runs/{REFERENCE_RUN}/record.md",
            "record_started_at": ref_metrics["started_at"],
            "record_recorded_at": _record_recorded_at(ref_record_text),
        },
        "reproduced": {
            "summary": "ml/artifacts/candidates/phase-01/reproduction_summary.json",
            "metrics": "ml/artifacts/candidates/phase-01/metrics.json",
            "run_record": "ml/artifacts/candidates/phase-01/run_record.json",
        },
        "test_access": {
            "decision": TEST_ACCESS_DECISION,
            "label": "authorized baseline reproduction",
            "note": "Evidence only; test locked for Phases 2-5.",
        },
        "fields": fields,
        "all_pass": all(f["pass"] for f in fields.values()),
        "reference_record_checked": "recorded_at" in ref_record_text and "val_accuracy" in ref_record_text,
    }


def write_comparison(out_dir: Path) -> dict:
    root = Path(__file__).resolve().parents[4]
    ref_metrics = read_json(root / "ml" / "artifacts" / "v2" / "metrics.json")
    ref_record = (root / "ml" / "artifacts" / "runs" / REFERENCE_RUN / "record.md").read_text(encoding="utf-8")
    rep_metrics = read_json(out_dir / "metrics.json")
    rep_summary = read_json(out_dir / "reproduction_summary.json")
    report = build_comparison(ref_metrics, ref_record, rep_metrics, rep_summary)
    write_json(out_dir / "baseline_comparison.json", report)
    return report

"""CLI for Phase 6 validation comparison, selection, freeze, and report."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import config
from .checks import run_checks
from .comparison import build_comparison, rank_candidates
from .data import sha256_file
from .freeze import canonical_hash, freeze_selected
from .handoff import render_handoff, render_report


def _write_json(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _self_test() -> tuple[bool, list[str]]:
    failures: list[str] = []
    expected_ids = set(config.CANDIDATE_IDS)
    if len(config.CANDIDATES) != 4:
        failures.append("expected four approved candidates")
    if config.CONTROL_ID not in expected_ids:
        failures.append("control missing from candidates")
    rows = [
        {
            "id": item.id,
            "phase": item.phase,
            "changed_factors": 0,
            "has_probability": item.has_probability,
            "order": item.order,
            "validation": {"macro_f1": config.CONTROL_VAL_MACRO_F1, "accuracy": config.CONTROL_VAL_ACCURACY},
        }
        for item in config.CANDIDATES
    ]
    ranked = [row["id"] for row in rank_candidates(rows)]
    if ranked[0] != config.CONTROL_ID:
        failures.append(f"tie-break selected {ranked[0]}")
    payload = {"a": 1, "b": [2, 3]}
    if canonical_hash(payload) != canonical_hash({"b": [2, 3], "a": 1}):
        failures.append("canonical hash is order-dependent")
    if canonical_hash(payload) == canonical_hash({"a": 1, "b": [2, 4]}):
        failures.append("canonical hash does not detect a change")
    if config.TEST_ACCESS.get("accessed") is not False:
        failures.append("test access is not locked")
    return not failures, failures


def run(out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    comparison = build_comparison()
    _write_json(out_dir / "comparison.json", comparison)
    selected_id = comparison["selected"]
    selected = next(row for row in comparison["candidates"] if row["id"] == selected_id)
    _write_json(
        out_dir / "selection.json",
        {
            "schema_version": config.SCHEMA_VERSION,
            "phase": config.PHASE,
            "selected": selected_id,
            "selection_metric": config.SELECTION_METRIC,
            "ranking": comparison["ranking"],
            "justification": comparison["selected_justification"],
            "rejected": comparison["ranking"][1:],
            "validation": selected["validation"],
            "threshold": selected["threshold"],
            "deltas": comparison["deltas"],
            "test_access": comparison["test_access"],
        },
    )
    _write_json(
        out_dir / "validation_metrics.json",
        {
            "selected": selected_id,
            "validation": selected["validation"],
            "confusion": selected["confusion"],
            "threshold": selected["threshold"],
            "errors": selected["errors"],
            "counts": comparison["validation_counts"],
        },
    )
    frozen = freeze_selected(comparison, out_dir)
    report = render_report(comparison, frozen)
    config.REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.REPORT_PATH.write_text(report + "\n", encoding="utf-8")
    (out_dir / "phase6_report.md").write_text(report + "\n", encoding="utf-8")
    (out_dir / "handoff.md").write_text(
        render_handoff(comparison, frozen, out_dir, config.REPORT_PATH), encoding="utf-8"
    )
    checks = run_checks(comparison, frozen, out_dir, config.REPORT_PATH)
    _write_json(out_dir / "checks.json", checks)
    summary = {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "status": "IN_PROGRESS (validation complete; test locked)",
        "selected": selected_id,
        "freeze_sha256": frozen["freeze_sha256"],
        "report": str(config.REPORT_PATH),
        "report_sha256": sha256_file(config.REPORT_PATH),
        "all_checks_pass": checks["all_pass"],
        "failed_checks": checks["failed"],
        "test_access": comparison["test_access"],
        "official_test": frozen["official_test"],
    }
    _write_json(out_dir / "run_summary.json", summary)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--out", type=Path, default=config.DEFAULT_OUT)
    args = parser.parse_args(argv)
    if args.self_test:
        ok, failures = _self_test()
        if not ok:
            print("SELF-TEST FAIL")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("SELF-TEST PASS 6/6")
        return 0
    if args.run:
        summary = run(args.out)
        print(json.dumps(summary, indent=2))
        return 0 if summary["all_checks_pass"] else 1
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())

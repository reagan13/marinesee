"""CLI for the one authorized Phase 6 official test run."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import config
from .data import read_json, sha256_file
from .handoff import render_handoff, render_report
from .test_eval import run_official


def _write(path: Path, document: dict) -> None:
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--run", action="store_true", help="execute the one authorized test")
    group.add_argument("--report", action="store_true", help="regenerate reports from existing evidence")
    parser.add_argument("--out", type=Path, default=config.DEFAULT_OUT)
    args = parser.parse_args(argv)
    comparison = read_json(args.out / "comparison.json")
    frozen = read_json(args.out / "frozen_config.json")
    if args.report:
        metrics = read_json(args.out / "official_metrics.json")
    else:
        metrics = run_official(args.out)
    report = render_report(comparison, frozen, metrics)
    config.REPORT_PATH.write_text(report + "\n", encoding="utf-8")
    (args.out / "phase6_report.md").write_text(report + "\n", encoding="utf-8")
    (args.out / "handoff.md").write_text(
        render_handoff(comparison, frozen, args.out, config.REPORT_PATH, metrics),
        encoding="utf-8",
    )
    summary = {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "status": metrics["status"],
        "selected": frozen["selected"],
        "freeze_sha256": frozen["freeze_sha256"],
        "raw_accuracy": metrics["raw"]["accuracy"],
        "raw_macro_f1": metrics["raw"]["macro_f1"],
        "accepted_accuracy": metrics["accepted"]["accuracy"],
        "accepted_coverage": metrics["accepted"]["coverage"],
        "study_line": metrics["study_line"],
        "test_rows_loaded": metrics["counts"]["loaded"],
        "runs_completed": metrics["test_access"]["runs_completed"],
        "report": str(config.REPORT_PATH),
        "report_sha256": sha256_file(config.REPORT_PATH),
    }
    _write(args.out / "official_test_summary.json", summary)
    _write(args.out / "run_summary.json", summary)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

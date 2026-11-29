"""Write the Phase 2 report, artifact copy, handoff, and proposed log row."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import config
from .acceptance import acceptance_status
from .generate_report import build_report


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def build_handoff(out_dir: Path, summary: dict[str, Any], git: dict[str, str]) -> str:
    comparison = _read(out_dir / "comparison.json")
    checks = _read(out_dir / "phase2_checks.json")
    winner = comparison["winner"]
    wrow = comparison["conditions"][winner]
    ac = acceptance_status(checks, comparison)
    return "\n".join([
        "PHASE: Phase 2 — Class Imbalance",
        "AGENT: Agent 2",
        "STATUS: REVIEW_REQUIRED",
        f"BRANCH: {git.get('branch', '')}",
        f"COMMIT: {git.get('commit', '')}",
        "EXPERIMENTS COMPLETED: " + ", ".join(config.CONDITION_IDS),
        f"WINNER / NO IMPROVEMENT: {winner} — {comparison['recommendation']}",
        f"VALIDATION METRICS: winner val accuracy {wrow['val_accuracy']:.10f}, "
        f"val macro F1 {wrow['val_macro_f1']:.10f}, Δ vs control {wrow['delta_vs_control_macro_f1']:+.10f}",
        "TEST METRICS (if authorized): none — test locked (D-011/D-012)",
        "FILES ADDED / MODIFIED: ml/experiments/seagrass_ml/imbalance/**, "
        "ml/artifacts/candidates/phase-02/**, "
        "ml/specs/seagrass-ml-improvement/reports/PHASE_2_IMBALANCE.md",
        "TESTS RUN: --self-test; schema validation; determinism full rerun; phase2_checks.json",
        "EVIDENCE PATHS: ml/artifacts/candidates/phase-02/comparison.json, "
        "phase2_checks.json, conditions/*/run_record.json",
        "ACCEPTANCE CRITERIA MET: " + ", ".join(
            key for key, item in ac.items() if item["met"]
        ),
        "ACCEPTANCE CRITERIA UNMET: " + (", ".join(
            key for key, item in ac.items() if not item["met"]
        ) or "none"),
        "KNOWN LIMITATIONS: validation-only; halophila_minor support 3; D-003 near-duplicate risk; "
        "D-004 local root; D-008 threshold OPEN",
        "DECISIONS REQUESTED: approve D-008 materiality threshold; confirm D-012 phase-scoped schema",
        "RECOMMENDED NEXT ACTION: orchestrator review; if promoted, carry the winner into Phase 6.",
        "",
    ])


def build_experiment_log_row(out_dir: Path, summary: dict[str, Any], git: dict[str, str]) -> str:
    comparison = _read(out_dir / "comparison.json")
    date = summary["finished_at"][:10]
    lines = [
        "# Proposed EXPERIMENT_LOG.md row (not applied)",
        "",
        "| Experiment ID | Phase | Owner | Date | Commit | Changed factor | Val macro F1 | Val acc | Test (if authorized) | Status | Record |",
        "|---|---|---|---|---|---|---:|---:|---|---|---|",
    ]
    for cid in config.CONDITION_IDS:
        row = comparison["conditions"][cid]
        lines.append(
            f"| P2-{cid} | 2 | Agent 2 | {date} | `{git.get('commit', '')}` | "
            f"{row['changed_factor']} | {row['val_macro_f1']:.6f} | {row['val_accuracy']:.6f} | "
            f"n/a — test locked (D-011/D-012) | REVIEW_REQUIRED | "
            f"`ml/artifacts/candidates/phase-02/conditions/{cid}/run_record.json` |"
        )
    lines.append("")
    lines.append(
        f"Winner: `{comparison['winner']}`; recommendation: {comparison['recommendation']} "
        f"(D-008 OPEN, +{comparison['materiality_threshold']:.3f})."
    )
    lines.append("")
    return "\n".join(lines)


def write_reports(*, out_dir: Path, summary: dict[str, Any], git: dict[str, str]) -> None:
    report = build_report(out_dir, summary, git)
    config.REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.REPORT_PATH.write_text(report, encoding="utf-8")
    (out_dir / "phase2_report.md").write_text(report, encoding="utf-8")
    (out_dir / "handoff.md").write_text(build_handoff(out_dir, summary, git), encoding="utf-8")
    (out_dir / "experiment_log_row.md").write_text(
        build_experiment_log_row(out_dir, summary, git), encoding="utf-8"
    )

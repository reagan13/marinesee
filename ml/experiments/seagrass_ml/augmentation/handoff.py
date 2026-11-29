"""Write the Phase 3 report copy, handoff note, and proposed experiment-log rows."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import config
from .generate_report import build_report


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def build_log_rows(out_dir: Path, git: dict[str, str]) -> str:
    comparison = _read(out_dir / "comparison.json")
    summary = _read(out_dir / "run_summary.json")
    date = summary["finished_at"][:10]
    lines = [
        "| Experiment ID | Phase | Owner | Date | Commit | Changed factor | Val macro F1 | Val acc | Test (if authorized) | Status | Record |",
        "|---|---|---|---|---|---|---:|---:|---|---|---|",
    ]
    for cid in config.CONDITION_IDS:
        row = comparison["conditions"][cid]
        lines.append(
            f"| P3-{cid} | 3 | Agent 3 | {date} | `{git.get('commit', '')}` | {row['changed_factor']} | "
            f"{row['val_macro_f1']:.6f} | {row['val_accuracy']:.6f} | "
            f"n/a — locked (D-012/D-013) | COMPLETE (pending review) | "
            f"`ml/artifacts/candidates/phase-03/conditions/{cid}/run_record.json` |"
        )
    return "\n".join(lines)


def write_reports(out_dir: Path, git: dict[str, str]) -> None:
    text = build_report(out_dir, git)
    config.REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.REPORT_PATH.write_text(text, encoding="utf-8")
    (out_dir / "phase3_report.md").write_text(text, encoding="utf-8")
    comparison = _read(out_dir / "comparison.json")
    (out_dir / "handoff.md").write_text(
        "\n".join(
            [
                "PHASE: Phase 3 — Data Augmentation",
                "AGENT: Agent 3",
                "STATUS: REVIEW_REQUIRED (report DRAFT — returned for orchestrator review)",
                f"BRANCH / COMMIT: {git.get('branch', '')} / {git.get('commit', '')}",
                "TEST METRICS: none — 245 rows counted, 0 images loaded (D-012/D-013)",
                f"WINNER / NO IMPROVEMENT: {comparison['winner']} — {comparison['recommendation']}",
                "DECISIONS REQUESTED: D-008 materiality approval; D-003/D-004 risks carried forward.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    (out_dir / "experiment_log_row.md").write_text(build_log_rows(out_dir, git), encoding="utf-8")

"""Render the Phase 7 integration report from packaged evidence."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ml.experiments.seagrass_ml.evaluation.data import read_json

from . import config


def _pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _per_class_table(per_class: dict[str, dict[str, Any]]) -> list[str]:
    lines = [
        "| Class | Precision | Recall | F1 | Support |",
        "|-------|----------:|-------:|---:|--------:|",
    ]
    for label, row in per_class.items():
        lines.append(
            f"| `{label}` | {row['precision']:.4f} | {row['recall']:.4f} | "
            f"{row['f1']:.4f} | {row['support']} |"
        )
    return lines


def render_report(artifact: dict[str, Any], checks: dict[str, Any]) -> str:
    metrics = read_json(config.ARTIFACT_DIR / "metrics.json")
    provenance = read_json(config.ARTIFACT_DIR / "provenance.json")
    lines = [
        "# Phase 7 — Integration and Final Validation",
        "",
        "**Status:** REVIEW_REQUIRED  ",
        "**Owner:** Agent 7  ",
        f"**Artifact:** `{config.ARTIFACT_DIR.relative_to(config.ROOT)}`  ",
        f"**Source freeze:** `{provenance['source']['freeze_sha256']}`  ",
        f"**Official test:** scored once; not rerun  ",
        "**Default model:** `v2` (unchanged; D-020)",
        "",
        "## 1. Summary",
        "",
        f"- Final configuration: `{metrics['candidate_id']}`",
        f"- Feature: `{metrics['feature_version']}` length `{metrics['feature_length']}`",
        f"- Validation accuracy / macro F1: `{metrics['val_accuracy']:.4f}` / `{metrics['val_macro_f1']:.4f}`",
        f"- Test accuracy / macro F1: `{metrics['test_accuracy']:.4f}` / `{metrics['test_macro_f1']:.4f}`",
        f"- Accepted test accuracy / coverage: `{metrics['test_accepted_accuracy']:.4f}` / `{_pct(metrics['test_accepted_coverage'])}`",
        f"- 85% line: `UNMET` (raw and accepted-photo claims)",
        f"- v3 artifact SHA-256: `{artifact['model_sha256']}`",
        "",
        "The frozen Phase 6 artifact was copied byte-for-byte. No retuning,",
        "threshold change, split change, or second test run occurred.",
        "",
        "## 2. Artifact",
        "",
        "| File | SHA-256 | Bytes |",
        "|------|---------|------:|",
    ]
    for name, item in artifact["files"].items():
        lines.append(f"| `{name}` | `{item['sha256']}` | {item['bytes']} |")
    lines.extend(
        [
            "",
            f"Provenance: `{config.ARTIFACT_DIR.relative_to(config.ROOT)}/provenance.json`  ",
            f"Metrics: `{config.ARTIFACT_DIR.relative_to(config.ROOT)}/metrics.json`  ",
            f"Checks: `{config.ARTIFACT_DIR.relative_to(config.ROOT)}/checks.json`",
            "",
            "## 3. Inference validation",
            "",
            "| Check | Result | Detail |",
            "|-------|--------|--------|",
        ]
    )
    for row in checks["checks"]:
        detail = str(row["detail"]).replace("|", "\\|")
        lines.append(f"| {row['check']} | {'PASS' if row['pass'] else 'FAIL'} | {detail} |")
    lines.extend(
        [
            "",
            "The health endpoint still reports `svm_v2` because `v2` remains the",
            "runtime default. The v3 contract check injects the v3 model into the",
            "existing handler; the API shape and Flutter parser are unchanged.",
            "",
            "## 4. Official test results",
            "",
            "| Metric | Value |",
            "|--------|------:|",
            f"| Raw accuracy | {metrics['test_accuracy']:.6f} |",
            f"| Raw macro F1 | {metrics['test_macro_f1']:.6f} |",
            f"| Raw weighted F1 | {metrics['test_weighted_f1']:.6f} |",
            f"| Accepted accuracy | {metrics['test_accepted_accuracy']:.6f} |",
            f"| Accepted coverage | {metrics['test_accepted_coverage']:.6f} |",
            f"| Accepted photos | {metrics['test_accepted']} / {metrics['test_rows']} |",
            f"| Retake threshold | {metrics['retake_threshold']} |",
            f"| 85% raw | {'MET' if metrics['study_line_met']['raw_accuracy_met'] else 'UNMET'} |",
            f"| 85% accepted | {'MET' if metrics['study_line_met']['accepted_accuracy_met'] else 'UNMET'} |",
            "",
            "### Per-class test results",
            "",
            *_per_class_table(metrics["per_class"]),
            "",
            "## 5. What helped / what did not",
            "",
            "- Imbalance: no material validation gain; kept `class_weight=None`.",
            "- Augmentation: `A2_current` retained as the approved control.",
            "- Features: `F0_v3_control` retained; `F7_morph_v4` was worse by `-0.010171`.",
            "- SVM: Phase 5 search found no material improvement.",
            "- Official test: raw `49.39%`, accepted-photo `60.00%` at `59.18%` coverage.",
            "",
            "## 6. Decisions",
            "",
            "- `D-016` Phase 6 validation authorization.",
            "- `D-017` frozen configuration selection.",
            "- `D-018` one official test run.",
            "- `D-019` Phase 6 approval and Phase 7 authorization.",
            "- `D-020` v3 packaging with `v2` kept as default.",
            "",
            "## 7. Limitations",
            "",
            "- Eight trainable classes; *Thalassia hemprichii* is held out.",
            "- Local dataset subset; Drive full dataset remains the study source.",
            "- Near-duplicate risk is unresolved (`D-003`).",
            "- Small per-class support; threshold/coverage trade-off.",
            "- Materiality threshold remains provisional (`D-008`).",
            "",
            "## 8. Handoff",
            "",
            "Reproduce packaging and checks:",
            "",
            "```bat",
            "cd D:\\pepot\\marinesee",
            ".venv\\Scripts\\python.exe -m ml.experiments.seagrass_ml.integration.run_phase7",
            "```",
            "",
            "Do not use `--run` on the official test runner again.",
            "",
            "## 9. Approval",
            "",
            "| Role | Name | Date | Status |",
            "|------|------|------|--------|",
            "| Agent 7 | | 19 Nov 2026 | Submitted |",
            "| Agent 6 | | | |",
            "| Orchestrator | | | |",
            "| Human owner | | | |",
            "",
        ]
    )
    return "\n".join(lines)


def write_report(artifact: dict[str, Any], checks: dict[str, Any]) -> Path:
    config.REPORT_PATH.write_text(render_report(artifact, checks), encoding="utf-8")
    return config.REPORT_PATH


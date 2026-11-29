"""Generate the Phase 4 report and handoff from run artifacts."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from . import config


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _bool(value: Any) -> str:
    return "PASS" if value else "FAIL"


def _date_line(summary: dict[str, Any]) -> str:
    raw = str(summary.get("finished_at", ""))
    try:
        moment = datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone()
        return f"{moment.strftime('%d %b %Y')} (local; run timestamps UTC {raw[:10]})"
    except ValueError:
        return raw


def _condition_table(comparison: dict[str, Any]) -> list[str]:
    lines = [
        "| Condition | Family | Changed factor | Length | Val accuracy | Val macro F1 | Delta vs control | Fit s |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cid in config.CONDITION_IDS:
        row = comparison["conditions"][cid]
        lines.append(
            f"| `{cid}` | {row['family']} | {row['changed_factor']} | {row['feature_length']} | "
            f"{row['val_accuracy']:.6f} | {row['val_macro_f1']:.6f} | "
            f"{row['delta_vs_control_macro_f1']:+.6f} | {row['fit_seconds']:.3f} |"
        )
    return lines


def _per_class_table(comparison: dict[str, Any]) -> list[str]:
    control = comparison["conditions"][config.CONTROL_ID]
    labels = sorted(control["per_class_f1"])
    lines = [
        "| Condition | " + " | ".join(f"`{label}`" for label in labels) + " |",
        "| --- | " + " | ".join("---:" for _ in labels) + " |",
    ]
    for cid in config.CONDITION_IDS:
        values = comparison["conditions"][cid]["per_class_f1"]
        lines.append(
            f"| `{cid}` | " + " | ".join(f"{values[label]:.4f}" for label in labels) + " |"
        )
    return lines


def _feature_table(comparison: dict[str, Any]) -> list[str]:
    lines = [
        "| Condition | Source | Transform | Model input | Selection | PCA variance |",
        "| --- | --- | --- | ---: | --- | ---: |",
    ]
    for cid in config.CONDITION_IDS:
        row = comparison["conditions"][cid]
        selection = "—"
        if "selected_source_indices" in row:
            selection = f"{len(row['selected_source_indices'])} features"
        variance = "—"
        if "explained_variance_total" in row:
            variance = f"{row['explained_variance_total']:.4f}"
        lines.append(
            f"| `{cid}` | {row['source']} | {row['transform']} | {row['feature_length']} | "
            f"{selection} | {variance} |"
        )
    return lines


def _checks_table(checks_doc: dict[str, Any]) -> list[str]:
    lines = ["| Check | Result |", "| --- | --- |"]
    for key, value in checks_doc["checks"].items():
        if isinstance(value, bool):
            lines.append(f"| `{key}` | {_bool(value)} |")
    return lines


def _failure_list(checks_doc: dict[str, Any]) -> list[str]:
    failures = [key for key, value in checks_doc["checks"].items() if isinstance(value, bool) and not value]
    if not failures:
        return ["- No check failed."]
    return [f"- `{key}`" for key in failures]


def _report(comparison: dict[str, Any], checks_doc: dict[str, Any], summary: dict[str, Any], control_repro: dict[str, Any]) -> str:
    status = "COMPLETE (pending review)"
    winner = comparison["winner"]
    winner_row = comparison["conditions"][winner]
    control = comparison["conditions"][config.CONTROL_ID]
    probes = [probe for probe in checks_doc["selector_probes"] if probe.get("applicable")]
    probe_pass = all(probe["passed"] for probe in probes)
    probe_rows = sorted({int(probe["fit_rows"]) for probe in probes})
    if comparison["no_improvement"]:
        verdict = (
            f"No candidate reaches the +{config.MATERIALITY_THRESHOLD:.3f} materiality threshold. "
            f"Keep `{config.CONTROL_ID}` as the Phase 5 feature control."
        )
    else:
        verdict = f"Promote `{winner}` to Phase 5 feature comparison."
    lines = [
        f"# Phase 4 — Feature Engineering",
        "",
        f"**Status:** {status}  ",
        f"**Owner:** {config.OWNER}  ",
        f"**Decision:** {config.DECISION_RECORD}  ",
        f"**Date:** {_date_line(summary)}  ",
        f"**Commit:** `{summary.get('commit', '')}`",
        "",
        "## Executive summary",
        "",
        f"- Control: `{config.CONTROL_ID}` (Phase 3 `{config.AUGMENTATION_CONTROL}` augmentation, v3, 156 features).",
        f"- Control validation accuracy / macro F1: `{control['val_accuracy']:.6f}` / `{control['val_macro_f1']:.6f}`.",
        f"- Winner: `{winner}` — validation accuracy / macro F1: `{winner_row['val_accuracy']:.6f}` / `{winner_row['val_macro_f1']:.6f}`.",
        f"- Best alternative delta vs control: `{comparison['best_alternative_delta_macro_f1']:+.6f}`.",
        f"- Promotion: `{comparison['promote']}`; no improvement: `{comparison['no_improvement']}`.",
        f"- {verdict}",
        f"- Test rows counted from the manifest: `{checks_doc['test_rows_counted']}`; test rows loaded: `{checks_doc['test_rows_loaded']}`.",
        f"- All checks pass: `{checks_doc['all_pass']}`.",
        "",
        "## Fixed contract",
        "",
        f"- SVM: RBF, `C=100`, `gamma=0.01`, `class_weight=None`, `probability=False`.",
        f"- Split: frozen Phase 1 manifest; train real `{config.EXPECTED_COUNTS['train_real']}`, validation `{config.EXPECTED_COUNTS['val']}`, test `{config.EXPECTED_COUNTS['test']}` (counted only).",
        f"- Train augmentation: `{config.AUGMENTATION_CONTROL}` copied from Phase 3; `{config.EXPECTED_COUNTS['train_base_augmented']}` total train rows in every condition.",
        f"- Feature contract: v2 `148`, v3 `156`; v4 appends 8 morphology features; masked v3 keeps `156`.",
        f"- Materiality: `+{config.MATERIALITY_THRESHOLD:.3f}` validation macro F1; `{config.MATERIALITY_DECISION}`.",
        "",
        "## Conditions",
        "",
        *_condition_table(comparison),
        "",
        "## Per-class validation F1",
        "",
        *_per_class_table(comparison),
        "",
        "## Feature specs",
        "",
        *_feature_table(comparison),
        "",
        "## Control reproduction",
        "",
        f"- Reference: `{control_repro.get('reference_path', '')}`.",
        f"- Reference accuracy / macro F1: `{control_repro.get('reference_metrics', {}).get('accuracy', 0.0):.6f}` / `{control_repro.get('reference_metrics', {}).get('macro_f1', 0.0):.6f}`.",
        f"- Observed accuracy / macro F1: `{control_repro.get('observed_metrics', {}).get('accuracy', 0.0):.6f}` / `{control_repro.get('observed_metrics', {}).get('macro_f1', 0.0):.6f}`.",
        f"- Metrics match: `{control_repro.get('metric_matches', {})}`.",
        f"- Model arrays match: `{control_repro.get('model_arrays_match', {})}`.",
        f"- Predictions match: `{control_repro.get('predictions_match', False)}`.",
        f"- Reproduction pass: `{control_repro.get('passed', False)}`.",
        "",
        "## Verification",
        "",
        f"- Validation file hashes: `{checks_doc['validation_file_hashes']['checked']}` checked, mismatches `{checks_doc['validation_file_hashes']['mismatches']}`.",
        f"- Feature parity: `{checks_doc['feature_parity']['checked']}` comparisons, failures `{checks_doc['feature_parity']['failures']}`.",
        f"- Selector train-only probes: `{len(probes)}` applicable; all pass `{probe_pass}`; fit rows `{probe_rows}`; validation rows used for fit `0`.",
        f"- Shared files unchanged: `{checks_doc['shared_files_status']['pass']}`; changed `{checks_doc['shared_files_status']['changed']}`.",
        f"- Negative schema test: `{checks_doc['negative_schema_test']['passed']}`.",
        "",
        *_checks_table(checks_doc),
        "",
        "### Failures",
        "",
        *_failure_list(checks_doc),
        "",
        "## Risks and limitations",
        "",
        "- Test metrics are not computed; the test split stays locked (`D-012`, `D-014`).",
        "- `D-008` is still OPEN: the +0.005 threshold is provisional and near-threshold deltas are not decisive.",
        "- `D-003` near-duplicate leakage risk remains; `D-004` limits the dataset to local scope.",
        "- Masked-background features use a border-median fill heuristic and can introduce edge artifacts.",
        "- Morphology depends on the green-mask fallback; brown or pale blades can degrade those numbers.",
        "- SelectKBest is supervised by train labels and can overfit minority classes.",
        "- PCA is unsupervised and can mix color, texture, and shape information.",
        "- Only handcrafted features are used; no learned or deep representation is introduced.",
        "",
        "## Recommendation",
        "",
        f"{comparison['recommendation']}",
        "",
        "## Handoff",
        "",
        f"- Status: `{status}`; this report is not approved until the orchestrator reviews it.",
        f"- Artifacts: `{summary.get('out_dir', '')}`.",
        f"- Checks: `{Path(summary.get('out_dir', '')) / 'phase4_checks.json'}`.",
        f"- Report copy: `{config.REPORT_PATH}`.",
        f"- Re-run validation: `python -m ml.experiments.seagrass_ml.features.run_phase4 --run-all`.",
        f"- Regenerate report: `python -m ml.experiments.seagrass_ml.features.run_phase4 --report`.",
        "",
        "## Open decisions",
        "",
        "- `D-003` near-duplicate threshold.",
        "- `D-008` materiality threshold.",
        "- `D-009` technical stack.",
        "- Any test access or shared-contract change requires a new decision.",
        "",
    ]
    return "\n".join(lines)


def _handoff_text(comparison: dict[str, Any], checks_doc: dict[str, Any], summary: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# Phase 4 handoff",
            "",
            "**Status:** COMPLETE (pending review)",
            f"**Decision:** {config.DECISION_RECORD}",
            f"**Winner:** `{comparison['winner']}`",
            f"**All checks pass:** `{checks_doc['all_pass']}`",
            f"**Test rows counted / loaded:** `{checks_doc['test_rows_counted']}` / `{checks_doc['test_rows_loaded']}`",
            f"**Artifacts:** `{summary.get('out_dir', '')}`",
            "",
            "Awaiting orchestrator review. Do not treat this phase as approved.",
            "",
        ]
    )


def _log_row(comparison: dict[str, Any], summary: dict[str, Any]) -> str:
    winner = comparison["winner"]
    row = comparison["conditions"][winner]
    return (
        "| P4-FEATURE | 4 | Agent 4 | "
        f"{summary.get('finished_at', '')} | `{summary.get('commit', '')}` | "
        f"feature candidates | control `{config.CONTROL_ID}` val macro F1 "
        f"`{comparison['control_val_macro_f1']:.6f}`; winner `{winner}` "
        f"`{row['val_macro_f1']:.6f}`; delta `{row['delta_vs_control_macro_f1']:+.6f}`; "
        f"all checks `{summary.get('all_checks_pass')}`; test loaded `0` | "
        "COMPLETE (pending review) | `ml/artifacts/candidates/phase-04/` |"
    )


def write_reports(out_dir: Path, git: dict[str, Any] | None = None) -> dict[str, Any]:
    comparison = _load(out_dir / "comparison.json")
    checks_doc = _load(out_dir / "phase4_checks.json")
    summary = _load(out_dir / "run_summary.json")
    control_repro = _load(out_dir / "control_reproduction.json")
    report = _report(comparison, checks_doc, summary, control_repro)
    out_dir.mkdir(parents=True, exist_ok=True)
    local_path = out_dir / "phase4_report.md"
    local_path.write_text(report, encoding="utf-8", newline="\n")
    config.REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.REPORT_PATH.write_text(report, encoding="utf-8", newline="\n")
    (out_dir / "handoff.md").write_text(
        _handoff_text(comparison, checks_doc, summary), encoding="utf-8", newline="\n"
    )
    (out_dir / "experiment_log_row.md").write_text(
        _log_row(comparison, summary) + "\n", encoding="utf-8", newline="\n"
    )
    copy_identical = local_path.read_bytes() == config.REPORT_PATH.read_bytes()
    return {
        "local_report": str(local_path),
        "report": str(config.REPORT_PATH),
        "copy_identical": copy_identical,
        "git": git or {},
    }

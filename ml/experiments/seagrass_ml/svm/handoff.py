"""Generate the Phase 5 report and handoff from saved artifacts."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from . import config


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _f(value: Any, digits: int = 6) -> str:
    if value is None:
        return "—"
    if isinstance(value, str):
        return value
    return f"{float(value):.{digits}f}"


def _date_line(summary: dict[str, Any]) -> str:
    raw = str(summary.get("finished_at", ""))
    try:
        moment = datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone()
        return f"{moment.strftime('%d %b %Y')} (local; run timestamps UTC {raw[:10]})"
    except ValueError:
        return raw


def _table(rows: list[dict[str, Any]]) -> list[str]:
    lines = [
        "| Candidate | Family | Kernel | C | gamma | class_weight | Val macro F1 | Val acc | Gap | Δ vs control |",
        "|---|---|---|---:|---:|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| `{candidate_id}` | {family} | {kernel} | {C} | {gamma} | {class_weight} | {f1} | {acc} | {gap} | {delta} |".format(
                candidate_id=row["candidate_id"],
                family=row["family"],
                kernel=row["kernel"],
                C=row["C"],
                gamma=row["gamma"] if row["gamma"] is not None else "—",
                class_weight=row["class_weight"] if row["class_weight"] is not None else "None",
                f1=_f(row["val_macro_f1"]),
                acc=_f(row["val_accuracy"]),
                gap=_f(row["gap_macro_f1"]),
                delta=_f(row.get("delta_macro_f1")),
            )
        )
    return lines


def _best(rows: list[dict[str, Any]], **filters: Any) -> dict[str, Any]:
    pool = [
        row
        for row in rows
        if all(row.get(key) == value for key, value in filters.items())
    ]
    if not pool:
        raise ValueError(f"no rows for filters {filters}")
    return max(pool, key=lambda row: (row["val_macro_f1"], row["val_accuracy"], -row["C"]))


def _per_class_table(per_class: dict[str, dict[str, Any]]) -> list[str]:
    if not per_class:
        return ["| — | — | — | — | — |"]
    ordered = sorted(
        per_class.items(),
        key=lambda item: (float(item[1]["f1"]), int(item[1]["support"]), item[0]),
    )
    return [
        f"| `{label}` | {_f(values['precision'])} | {_f(values['recall'])} | {_f(values['f1'])} | {values['support']} |"
        for label, values in ordered
    ]


def write_reports(out_dir: Path, report_path: Path) -> dict[str, Any]:
    summary = _read_json(out_dir / "run_summary.json")
    space = _read_json(out_dir / "search_space.json")
    results = _read_json(out_dir / "search_results.json")
    comparison = _read_json(out_dir / "comparison.json")
    checks = _read_json(out_dir / "checks.json")
    winner_metrics = _read_json(out_dir / "winner" / "metrics.json")
    threshold = _read_json(out_dir / "winner" / "threshold.json")

    rows = results["rows"]
    control = comparison["control"]
    winner = comparison["winner"]
    for row in rows:
        row["delta_macro_f1"] = float(row["val_macro_f1"] - control["val_macro_f1"])
    ordered = sorted(
        rows,
        key=lambda row: (-row["val_macro_f1"], -row["val_accuracy"], row["C"], row["order"]),
    )
    best_rbf = _best(rows, kernel="rbf")
    best_linear = _best(rows, kernel="linear")
    best_balanced = max(
        [row for row in rows if row["class_weight"] == "balanced"],
        key=lambda row: (row["val_macro_f1"], row["val_accuracy"], -row["C"]),
    )
    status = "COMPLETE (pending review)"
    conclusion = (
        f"no improvement; retain `{config.CONTROL_ID}`"
        if comparison["no_improvement"]
        else f"promote `{winner['candidate_id']}`"
    )
    all_pass = bool(checks["all_pass"])

    lines = [
        "# Phase 5 — SVM Optimization",
        "",
        f"**Status:** {status}  ",
        f"**Owner:** {config.OWNER}  ",
        f"**Decision:** {config.DECISION_RECORD}  ",
        f"**Date:** {_date_line(summary)}  ",
        f"**Commit:** `{summary.get('commit', '')}`  ",
        f"**Feature contract:** `{config.FEATURE_VERSION}`, length `{config.FEATURE_LENGTH}`, augmentation `{config.AUGMENTATION_CONTROL}`  ",
        f"**Control:** `{config.CONTROL_ID}`  ",
        f"**Winner:** `{winner['candidate_id']}`  ",
        f"**Conclusion:** {conclusion}  ",
        f"**All checks pass:** `{all_pass}`",
        "",
        "## Summary",
        "",
        f"- Declared search: `{len(config.CANDIDATES)}` candidates from the RBF grid, linear grid, and class-weight interactions.",
        f"- Control validation macro F1: `{_f(control['val_macro_f1'])}`; accuracy `{_f(control['val_accuracy'])}`.",
        f"- Winner validation macro F1: `{_f(winner['val_macro_f1'])}`; accuracy `{_f(winner['val_accuracy'])}`.",
        f"- Delta vs control: macro F1 `{_f(comparison['delta_macro_f1'])}`; accuracy `{_f(comparison['delta_accuracy'])}`.",
        f"- Materiality threshold: `{_f(config.MATERIALITY_THRESHOLD, 3)}` ({config.MATERIALITY_DECISION}); material: `{comparison['materially_better']}`; promote: `{comparison['promote']}`.",
        f"- Train/validation gap delta: `{_f(comparison['gap_delta_macro_f1'])}`; stability guard `{_f(config.MAX_GAP_INCREASE, 2)}`; stability OK: `{comparison['stability_ok']}`.",
        f"- Test access: `{summary['test_access']['accessed']}`; rows counted `{summary['test_rows_counted']}`; rows loaded `{summary['test_rows_loaded']}`.",
        "",
        "## Declared search space",
        "",
        "| Item | Declaration |",
        "|---|---|",
        f"| Control | RBF `C=100`, `gamma=0.01`, `class_weight=None`; v3; A2_current |",
        f"| RBF grid | C `{list(config.RBF_C)}`; gamma `{list(config.RBF_GAMMA)}`; `class_weight=None` |",
        f"| Linear grid | C `{list(config.LINEAR_C)}`; `class_weight=None` |",
        f"| Class weights | balanced RBF C `{list(config.BALANCED_RBF_C)}`, gamma `{list(config.BALANCED_RBF_GAMMA)}`; balanced linear C `{list(config.BALANCED_LINEAR_C)}` |",
        f"| Selection | validation macro F1; tie-break {config.SELECTION_TIE_BREAK} |",
        f"| Refit | search `probability=False`; winner `probability=True`; threshold on validation only |",
        f"| Test | locked; no test metrics in records |",
        "",
        "## Full validation results",
        "",
        "Sorted by validation macro F1. The full machine-readable grid is in `search_results.json`.",
        "",
        *_table(ordered),
        "",
        "## Factor comparisons",
        "",
        "| Comparison | Best candidate | Val macro F1 | Val acc | Gap |",
        "|---|---|---:|---:|---:|",
        f"| Best RBF | `{best_rbf['candidate_id']}` | {_f(best_rbf['val_macro_f1'])} | {_f(best_rbf['val_accuracy'])} | {_f(best_rbf['gap_macro_f1'])} |",
        f"| Best linear | `{best_linear['candidate_id']}` | {_f(best_linear['val_macro_f1'])} | {_f(best_linear['val_accuracy'])} | {_f(best_linear['gap_macro_f1'])} |",
        f"| Best balanced | `{best_balanced['candidate_id']}` | {_f(best_balanced['val_macro_f1'])} | {_f(best_balanced['val_accuracy'])} | {_f(best_balanced['gap_macro_f1'])} |",
        "",
        "## Winner refit",
        "",
        f"- Winner search metrics: macro F1 `{_f(winner['val_macro_f1'])}`, accuracy `{_f(winner['val_accuracy'])}`, gap `{_f(winner['gap_macro_f1'])}`.",
        f"- Probability refit validation metrics: macro F1 `{_f(winner_metrics['validation_metrics']['macro_f1'])}`, accuracy `{_f(winner_metrics['validation_metrics']['accuracy'])}`.",
        f"- `predict_proba` available: `{checks['winner']['has_predict_proba']}`.",
        f"- Frozen retake threshold: `{_f(threshold['retake_threshold'], 2)}`; rule: `{threshold['retake_rule']}`.",
        f"- Accepted validation accuracy: `{_f(threshold['val_accepted_accuracy'])}`; coverage: `{_f(threshold['val_accepted_coverage'])}`.",
        f"- Accepted validation accuracy meets the 85% study line: `{threshold['study_line_met']}`.",
        f"- Winner artifact: `winner/model.joblib` with `feature_spec.json`, `label_map.json`, `metrics.json`, `threshold.json`.",
        "",
        "## Per-class validation (winner)",
        "",
        "| Class | Precision | Recall | F1 | Support |",
        "|---|---:|---:|---:|---:|",
        *_per_class_table(winner_metrics.get("per_class_validation", {})),
        "",
        "## Checks",
        "",
        f"- Manifest hash match: `{checks['checks']['manifest_hash_match']}`.",
        f"- Split fingerprint match: `{checks['checks']['split_fingerprint_match']}`.",
        f"- Control reproduction: `{checks['checks']['control_reproduction']}`.",
        f"- Determinism: `{checks['checks']['determinism']}`.",
        f"- Schemas valid: `{checks['checks']['schemas_valid']}`; negative test rejected: `{checks['checks']['negative_schema_test']}`.",
        f"- Test lock: `{checks['checks']['test_lock']}`; test rows counted/loaded `{checks['counts']['test_rows_counted']}`/`{checks['counts']['test_rows_loaded']}`.",
        f"- Shared `ml/src` unchanged: `{checks['checks']['shared_files_unchanged']}`.",
        f"- Failed checks: `{checks['failed']}`.",
        "",
        "## Decision",
        "",
        f"- Winner: `{winner['candidate_id']}`; parameters `{winner['kernel']}`, `C={winner['C']}`, `gamma={winner['gamma']}`, `class_weight={winner['class_weight']}`.",
        f"- Materially better than control: `{comparison['materially_better']}`; stability OK: `{comparison['stability_ok']}`; promote: `{comparison['promote']}`; no improvement: `{comparison['no_improvement']}`.",
        "- A higher validation score with a larger train/validation gap is not automatically better; the gap and stability guard are reported.",
        "",
        "## Limitations and open decisions",
        "",
        "- Validation-only experiment; the test split is locked (D-012/D-015).",
        "- +0.005 materiality remains provisional (D-008 OPEN).",
        "- Local-only dataset (D-004) and eight trainable classes; *Thalassia hemprichii* is held out.",
        "- D-003 near-duplicate risk remains open; scores may be slightly optimistic.",
        "- Probability calibration can change confidence behavior; the threshold is frozen on validation only.",
        "- sklearn 1.9 warns that `SVC(probability=True)` is deprecated for removal in 1.11; Phase 5 follows the approved contract, so revisit calibration before Phase 7.",
        "",
        "## Handoff",
        "",
        f"- Status: `{status}`; awaiting orchestrator review.",
        f"- Artifacts: `{out_dir}`.",
        f"- Report: `{report_path}`.",
        "- Shared `ml/src` changes requested: none.",
        "- Open decisions: D-008 materiality remains provisional; D-003 near-duplicate risk remains open.",
        "- Do not treat Phase 5 as approved or promote the winner before the orchestrator decision.",
    ]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines) + "\n"
    report_path.write_text(text, encoding="utf-8")
    (out_dir / "phase5_report.md").write_text(text, encoding="utf-8")

    handoff = [
        "# Phase 5 handoff",
        "",
        f"**Status:** {status}",
        f"**Decision:** {config.DECISION_RECORD}",
        f"**Winner:** `{winner['candidate_id']}`",
        f"**All checks pass:** `{all_pass}`",
        f"**Test rows counted / loaded:** `{summary['test_rows_counted']}` / `{summary['test_rows_loaded']}`",
        f"**Artifacts:** `{out_dir}`",
        "",
        "Awaiting orchestrator review. Do not treat this phase as approved.",
    ]
    (out_dir / "handoff.md").write_text("\n".join(handoff) + "\n", encoding="utf-8")

    log_row = (
        f"| P5-SVM | 5 | {config.OWNER} | {summary['finished_at']} | "
        f"`{summary.get('commit', '')}` | SVM kernel/C/gamma/class-weight search on fixed v3/A2 | "
        f"control `{config.CONTROL_ID}` val macro F1 `{_f(control['val_macro_f1'])}`; "
        f"winner `{winner['candidate_id']}` `{_f(winner['val_macro_f1'])}`; "
        f"delta `{_f(comparison['delta_macro_f1'])}`; all checks `{all_pass}`; test loaded `0` | "
        f"{status} | `{out_dir}/` |"
    )
    (out_dir / "experiment_log_row.md").write_text(log_row + "\n", encoding="utf-8")

    selected_ids = {config.CONTROL_ID, winner["candidate_id"], best_rbf["candidate_id"], best_linear["candidate_id"], best_balanced["candidate_id"]}
    selected = [row for row in ordered if row["candidate_id"] in selected_ids]
    log_lines = []
    for row in selected:
        log_lines.append(
            f"| P5-{row['candidate_id']} | 5 | {config.OWNER} | {summary['finished_at']} | "
            f"`{summary.get('commit', '')}` | {row['changed_factor']} | "
            f"{_f(row['val_macro_f1'])} | {_f(row['val_accuracy'])} | "
            f"n/a — locked (D-012/D-015) | COMPLETE (pending review) | "
            f"`{out_dir}/conditions/{row['candidate_id']}/run_record.json` |"
        )
    (out_dir / "experiment_log_rows.md").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    return {
        "report": str(report_path),
        "copy": str(out_dir / "phase5_report.md"),
        "handoff": str(out_dir / "handoff.md"),
        "log_row": str(out_dir / "experiment_log_row.md"),
        "log_rows": str(out_dir / "experiment_log_rows.md"),
        "all_checks_pass": all_pass,
        "status": status,
        "winner": winner["candidate_id"],
    }

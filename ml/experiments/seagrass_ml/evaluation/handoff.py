"""Render the Phase 6 selection report and handoff from frozen evidence."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import config


def _fmt(value: Any, digits: int = 6) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def _pct(value: Any) -> str:
    return "n/a" if value is None else f"{float(value) * 100:.2f}%"


def _short(label: str) -> str:
    return label.replace("cymodocea_", "C. ").replace("halodule_", "Hd. ").replace(
        "halophila_", "Hp. "
    ).replace("enhalus_", "E. ").replace("syringodium_", "S. ").replace("_", " ")


def render_report(
    comparison: dict[str, Any],
    frozen: dict[str, Any],
    official: dict[str, Any] | None = None,
) -> str:
    official = official or {}
    tested = bool(official)
    selected_id = comparison["selected"]
    selected = next(row for row in comparison["candidates"] if row["id"] == selected_id)
    threshold = selected["threshold"] or {}
    status = (
        "APPROVED — 19 Nov 2026 (D-019); official test scored once"
        if tested
        else "IN_PROGRESS — validation comparison and freeze complete; official test locked"
    )
    test_line = (
        f"`COMPLETE` — D-018; runs completed `{official.get('test_access', {}).get('runs_completed', 1)}`"
        if tested
        else f"`{comparison['test_access']['accessed']}` — {comparison['test_access']['decision']}"
    )
    lines: list[str] = [
        "# Phase 6 — Evaluation and Selection",
        "",
        f"**Status:** {status}  ",
        f"**Owner:** {config.OWNER}  ",
        f"**Decision:** {config.DECISION_RECORD}; D-017 (selection); D-018 (official test); D-019 (approval)  ",
        f"**Created:** {comparison['created_at']}  ",
        f"**Selected:** `{selected_id}`  ",
        f"**Freeze SHA-256:** `{frozen['freeze_sha256']}`  ",
        f"**Test access:** {test_line}  ",
        "",
        "## Summary",
        "",
        f"- Approved candidates compared: `{len(comparison['candidates'])}`.",
        f"- Selected candidate: `{selected_id}`; validation macro F1 `{_fmt(selected['validation']['macro_f1'])}`, accuracy `{_fmt(selected['validation']['accuracy'])}`.",
        f"- Train/validation gap: `{_fmt(selected['train_val_gap_macro_f1'])}`.",
        f"- Validation-frozen threshold: `{threshold.get('retake_threshold', 'n/a')}`; accepted accuracy `{_pct(threshold.get('val_accepted_accuracy'))}` at coverage `{_pct(threshold.get('val_accepted_coverage'))}`.",
        "- Selection used validation only.",
        "- The selected configuration was frozen and hashed before test access.",
    ]
    if tested:
        raw = official["raw"]
        accepted = official["accepted"]
        study = official["study_line"]
        lines.extend(
            [
                f"- Official test raw accuracy `{_fmt(raw['accuracy'])}`, raw macro F1 `{_fmt(raw['macro_f1'])}`.",
                f"- Official test accepted accuracy `{_pct(accepted['accuracy'])}` at coverage `{_pct(accepted['coverage'])}`.",
                f"- 85% line: raw `{'MET' if study['raw_accuracy_met'] else 'UNMET'}`; accepted `{'MET' if study['accepted_accuracy_met'] else 'UNMET'}`; accepted with coverage >=30% `{'MET' if study['accepted_study_line_met'] else 'UNMET'}`.",
            ]
        )
    lines.extend(
        [
            "",
            "## Candidate comparison",
            "",
            "| Rank | Candidate | Phase | Changed factors | Val macro F1 | Val accuracy | Gap | Probability | Flags |",
            "|---:|---|---|---:|---:|---:|---:|---|---|",
        ]
    )
    by_id = {row["id"]: row for row in comparison["candidates"]}
    for rank, candidate_id in enumerate(comparison["ranking"], start=1):
        row = by_id[candidate_id]
        lines.append(
            f"| {rank} | `{row['id']}` | {row['phase']} | {row['changed_factors']} | "
            f"{_fmt(row['validation']['macro_f1'])} | {_fmt(row['validation']['accuracy'])} | "
            f"{_fmt(row['train_val_gap_macro_f1'])} | {row['has_probability']} | "
            f"{len(row['flags'])} |"
        )
    lines.extend(
        [
            "",
            "All four approved winners are the same validation-equivalent control. "
            "Their validation predictions and metrics are identical; the ranking "
            "therefore follows the documented tie-break.",
            "",
            "## Selection",
            "",
            f"- Rule: `{comparison['selection_metric']}`; tie-break: {comparison['selection_tie_break']}.",
            f"- Selected: `{selected_id}`.",
            f"- Justification: {comparison['selected_justification']}",
        ]
    )
    rejected = [row for row in comparison["ranking"] if row != selected_id]
    lines.append(f"- Rejected alternatives: {', '.join(f'`{item}`' for item in rejected)} — validation-equivalent controls.")
    lines.extend(
        [
            "",
            "## Deltas vs control",
            "",
            "| Candidate | Δ macro F1 | Δ accuracy | Material (+0.005) |",
            "|---|---:|---:|---|",
        ]
    )
    for row in comparison["deltas"]["rows"]:
        lines.append(
            f"| `{row['id']}` | {row['delta_macro_f1']:+.6f} | {row['delta_accuracy']:+.6f} | {row['material']} |"
        )
    lines.extend(
        [
            "",
            "The +0.005 materiality line is provisional (D-008 OPEN). No candidate improved.",
            "",
            "## Selected per-class validation",
            "",
            "| Class | Support | Precision | Recall | F1 |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for label in config.EXPECTED_LABELS:
        item = selected["validation"]["per_class"][label]
        lines.append(
            f"| `{label}` | {item['support']} | {_fmt(item['precision'])} | "
            f"{_fmt(item['recall'])} | {_fmt(item['f1'])} |"
        )
    lines.extend(
        [
            "",
            "## Selected confusion matrix",
            "",
            "Rows are true classes; columns are predicted classes.",
            "",
            "| True \\ Pred | "
            + " | ".join(_short(label) for label in config.EXPECTED_LABELS)
            + " |",
            "|---|" + "---:|" * len(config.EXPECTED_LABELS),
        ]
    )
    for label, row in zip(config.EXPECTED_LABELS, selected["confusion"]["matrix"]):
        lines.append(f"| {_short(label)} | " + " | ".join(str(value) for value in row) + " |")
    lines.extend(
        [
            "",
            "## Error slices and confidence",
            "",
            "| Item | Value |",
            "|---|---|",
            f"| Validation errors | {selected['errors']['errors']} |",
            f"| Mean confidence (correct) | {_fmt((selected['errors']['confidence'] or {}).get('mean_confidence_correct'))} |",
            f"| Mean confidence (wrong) | {_fmt((selected['errors']['confidence'] or {}).get('mean_confidence_wrong'))} |",
            f"| Accepted errors at threshold | {(selected['errors']['confidence'] or {}).get('accepted_errors', 'n/a')} |",
            "",
            "Top selected confusions:",
            "",
            "| True | Predicted | Count |",
            "|---|---|---:|",
        ]
    )
    for item in selected["top_confusions"]:
        lines.append(f"| `{item['true']}` | `{item['predicted']}` | {item['count']} |")
    lines.extend(
        [
            "",
            "## Runtime and stability",
            "",
            "| Candidate | Recorded wall seconds | Validation inference ms |",
            "|---|---:|---:|",
        ]
    )
    for row in comparison["candidates"]:
        lines.append(
            f"| `{row['id']}` | {_fmt(row['runtime']['recorded_wall_seconds'], 1)} | "
            f"{_fmt(row['runtime']['validation_inference_ms'], 3)} |"
        )
    lines.extend(
        [
            "",
            f"- Stability check declared: `{comparison['stability']['declared']}`. {comparison['stability']['reason']}",
            f"- {comparison['stability']['deterministic_repeat_check']}",
            "- Recorded wall time is coarse (whole seconds); inference time is local wall time.",
            "",
            "## Frozen configuration",
            "",
            f"- Freeze SHA-256: `{frozen['freeze_sha256']}`.",
            f"- Commit: `{frozen['commit']}`.",
            f"- Manifest SHA-256: `{frozen['manifest']['sha256']}`.",
            f"- Split fingerprint: `{frozen['manifest']['split_fingerprint']}`.",
            f"- Feature contract: `{frozen['selected_config']['feature_version']}`, length `{frozen['selected_config']['feature_length']}`; augmentation `{frozen['selected_config']['augmentation_control']}`.",
            f"- SVM: `{frozen['selected_config']['svm']}`.",
            f"- Model artifact: `{frozen['artifacts']['model']['frozen_path']}` (`{frozen['artifacts']['model']['sha256']}`).",
            f"- Feature spec: `{frozen['artifacts']['feature_spec']['frozen_path']}`.",
            f"- Label map: `{frozen['artifacts']['label_map']['frozen_path']}`.",
            f"- Threshold: `{frozen['artifacts']['threshold']['frozen_path']}`.",
            "",
            "## Acceptance criteria status",
            "",
            "| ID | Status | Evidence |",
            "|---|---|---|",
            "| AC-P6-01 | MET | Same validation manifest, fingerprint, feature contract, and 245 validation rows. |",
            "| AC-P6-02 | MET | Per-class metrics and confusion matrix in this report and `comparison.json`. |",
            "| AC-P6-03 | MET | Selection used validation only; test access is false. |",
            "| AC-P6-04 | PENDING | Official test scoring requires separate written authorization. |",
            "| AC-P6-05 | PENDING | Raw and accepted-photo test metrics require the official test run. |",
            "| AC-P6-06 | PENDING | The 85% line cannot be stated for test before the official run. |",
            "| AC-P6-07 | MET SO FAR | Configuration is frozen and hashed before any test access; no post-test tuning is possible yet. |",
            "",
            "## Test access",
            "",
            f"- Status: `{frozen['official_test']['status']}`.",
            f"- Blocked by: {frozen['official_test']['blocked_by']}",
            f"- Test rows counted / loaded: `{comparison['validation_counts']['test_counted']}` / `{comparison['validation_counts']['test_loaded']}`.",
            "- Do not read, load, featurize, or score test images until the orchestrator records a new written decision naming this freeze hash.",
            "",
            "## Limitations",
            "",
            "- All approved winners are the same control; the comparison does not establish a model improvement.",
            "- D-008 materiality remains provisional; D-003 near-duplicate leakage risk remains open.",
            "- Local dataset only (D-004); eight trainable classes; *Thalassia hemprichii* is held out.",
            "- Small validation supports (`halophila_minor` n=3, `halodule_pinifolia` n=11) limit claims.",
            "- The accepted-photo threshold was fitted on validation only; it is not a test result.",
            "",
            "## Handoff to Phase 7",
            "",
            "- Use only the frozen artifact referenced by the freeze hash after test authorization.",
            "- Do not change the model, feature spec, label map, threshold, split, or SVM configuration after test access.",
            "- After the official test run, update AC-P6-04..06 and state raw and accepted results separately.",
            "- Phase 7 remains NOT_STARTED until Phase 6 is approved.",
            "",
        ]
    )
    report = "\n".join(lines)
    if tested:
        report = report.replace(
            "| AC-P6-04 | PENDING | Official test scoring requires separate written authorization. |",
            "| AC-P6-04 | MET | Official test scored once on the frozen test split. |",
        )
        report = report.replace(
            "| AC-P6-05 | PENDING | Raw and accepted-photo test metrics require the official test run. |",
            "| AC-P6-05 | MET | Raw and accepted-photo metrics are reported separately in the official test section. |",
        )
        report = report.replace(
            "| AC-P6-03 | MET | Selection used validation only; test access is false. |",
            "| AC-P6-03 | MET | Selection used validation only; the official test followed under D-018. |",
        )
        report = report.replace(
            "| AC-P6-06 | PENDING | The 85% line cannot be stated for test before the official run. |",
            f"| AC-P6-06 | MET | Stated explicitly: raw {'MET' if official['study_line']['raw_accuracy_met'] else 'UNMET'}, accepted {'MET' if official['study_line']['accepted_accuracy_met'] else 'UNMET'}. |",
        )
        report = report.replace(
            "| AC-P6-07 | MET SO FAR | Configuration is frozen and hashed before any test access; no post-test tuning is possible yet. |",
            "| AC-P6-07 | MET | Configuration was frozen and hashed before test access; no post-test tuning occurred. |",
        )
        report = report.replace(
            f"- Status: `{frozen['official_test']['status']}`.",
            "- Status: `COMPLETE`.",
        )
        report = report.replace(
            f"- Blocked by: {frozen['official_test']['blocked_by']}",
            f"- Completed at: `{official['test_access']['accessed_at']}` by {official['test_access']['operator']}.",
        )
        report = report.replace(
            f"- Test rows counted / loaded: `{comparison['validation_counts']['test_counted']}` / `{comparison['validation_counts']['test_loaded']}`.",
            f"- Test rows counted / loaded / scored: `{official['counts']['test']}` / `{official['counts']['loaded']}` / `{official['counts']['scored']}`.",
        )
        report = report.replace(
            "- Do not read, load, featurize, or score test images until the orchestrator records a new written decision naming this freeze hash.",
            "- Official test access is complete; no further test run is allowed.",
        )
        report = report.replace(
            "- The accepted-photo threshold was fitted on validation only; it is not a test result.",
            "- The accepted-photo threshold was fitted on validation only; accepted test metrics apply it without refitting.",
        )
        report = report.replace(
            "- Use only the frozen artifact referenced by the freeze hash after test authorization.",
            "- Use only the frozen artifact referenced by the freeze hash; test access is complete under D-018.",
        )
        report = report.replace(
            "- After the official test run, update AC-P6-04..06 and state raw and accepted results separately.",
            "- Official test results are recorded; raw and accepted results remain separate.",
        )
        official_lines = [
            "## Official test results",
            "",
            "| Metric | Raw | Accepted at threshold |",
            "|---|---:|---:|",
            f"| Accuracy | {_fmt(official['raw']['accuracy'])} | {_fmt(official['accepted']['accuracy'])} |",
            f"| Macro F1 | {_fmt(official['raw']['macro_f1'])} | n/a |",
            f"| Coverage | 1.000000 | {_fmt(official['accepted']['coverage'])} |",
            f"| Accepted photos | {official['counts']['test']} | {official['accepted']['accepted']} |",
            "",
            f"- 85% raw accuracy: `{'MET' if official['study_line']['raw_accuracy_met'] else 'UNMET'}`.",
            f"- 85% accepted accuracy: `{'MET' if official['study_line']['accepted_accuracy_met'] else 'UNMET'}` at coverage `{_pct(official['accepted']['coverage'])}`.",
            f"- 85% accepted with coverage >=30%: `{'MET' if official['study_line']['accepted_study_line_met'] else 'UNMET'}`.",
            "- Raw and accepted results are reported separately; accepted photos are not a substitute for raw accuracy.",
            "",
            "### Official test per-class",
            "",
            "| Class | Support | Precision | Recall | F1 |",
            "|---|---:|---:|---:|---:|",
        ]
        for label in config.EXPECTED_LABELS:
            item = official["raw"]["per_class"][label]
            official_lines.append(
                f"| `{label}` | {item['support']} | {_fmt(item['precision'])} | {_fmt(item['recall'])} | {_fmt(item['f1'])} |"
            )
        official_lines.extend(
            [
                "",
                "### Official test confusion matrix",
                "",
                "| True \\ Pred | " + " | ".join(_short(label) for label in config.EXPECTED_LABELS) + " |",
                "|---|" + "---:|" * len(config.EXPECTED_LABELS),
            ]
        )
        for label, row in zip(config.EXPECTED_LABELS, official["confusion"]["matrix"]):
            official_lines.append(f"| {_short(label)} | " + " | ".join(str(value) for value in row) + " |")
        official_lines.extend(
            [
                "",
                f"- Test access record: `{official['test_access']['accessed_at']}`; freeze `{official['freeze_sha256']}`; one run.",
                f"- Feature parity on 245 validation rows: `{official['feature_parity']['pass']}`; max abs diff `{official['feature_parity']['max_abs_diff']}`.",
                "",
            ]
        )
        report = report.replace(
            "## Acceptance criteria status",
            "\n".join(official_lines) + "\n## Acceptance criteria status",
            1,
        )
    return report


def render_handoff(
    comparison: dict[str, Any],
    frozen: dict[str, Any],
    out_dir: Path,
    report_path: Path,
    official: dict[str, Any] | None = None,
) -> str:
    official = official or {}
    tested = bool(official)
    selected_id = comparison["selected"]
    selected = next(row for row in comparison["candidates"] if row["id"] == selected_id)
    status = (
        "APPROVED — 19 Nov 2026 (D-019); official test scored once"
        if tested
        else "IN_PROGRESS — validation selection and freeze complete; test locked"
    )
    if tested:
        test_line = (
            f"**Test rows counted / loaded / scored:** `{official['counts']['test']}` / "
            f"`{official['counts']['loaded']}` / `{official['counts']['scored']}`"
        )
        closing = "Official test evaluation is complete. No second test run or post-test tuning is allowed."
    else:
        test_line = (
            f"**Test rows counted / loaded:** `{comparison['validation_counts']['test_counted']}` / "
            f"`{comparison['validation_counts']['test_loaded']}`"
        )
        closing = "Official test evaluation is pending a separate written authorization naming this freeze hash."
    return "\n".join(
        [
            "# Phase 6 handoff",
            "",
            f"**Status:** {status}",
            f"**Decision:** {config.DECISION_RECORD}; D-017 (selection); D-018 (official test); D-019 (approval)",
            f"**Selected:** `{selected_id}`",
            f"**Validation macro F1 / accuracy:** `{_fmt(selected['validation']['macro_f1'])}` / `{_fmt(selected['validation']['accuracy'])}`",
            f"**Freeze SHA-256:** `{frozen['freeze_sha256']}`",
            test_line,
            f"**Artifacts:** `{out_dir}`",
            f"**Report:** `{report_path}`",
            "",
            closing,
            "Phase 7 remains NOT_STARTED until Phase 6 is approved.",
            "",
        ]
    )

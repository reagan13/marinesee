"""Generate the Phase 2 report from the validated artifact JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ml.src.dataset_contract import TRAINABLE_SPECIES

from . import config
from .acceptance import acceptance_status


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _f(value: float, digits: int = 6) -> str:
    return f"{float(value):.{digits}f}"


def _conditions_table(comparison: dict[str, Any]) -> list[str]:
    lines = ["| Condition | Val acc | Val macro F1 | Δ vs control | Δ vs P1 balanced | Treated rows | Fit s |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    rows = comparison["conditions"]
    for cid in config.CONDITION_IDS:
        row = rows[cid]
        lines.append(
            f"| `{cid}` | {_f(row['val_accuracy'])} | {_f(row['val_macro_f1'])} | "
            f"{row['delta_vs_control_macro_f1']:+.6f} | {row['delta_vs_phase1_balanced_macro_f1']:+.6f} | "
            f"{sum(row['counts_after'].values())} | {row['fit_seconds']:.4f} |"
        )
    return lines


def _counts_table(comparison: dict[str, Any]) -> list[str]:
    lines = ["| Condition | Before per class | After per class |", "|---|---|---|"]
    for cid in config.CONDITION_IDS:
        row = comparison["conditions"][cid]
        before = ", ".join(f"{k}:{v}" for k, v in row["counts_before"].items())
        after = ", ".join(f"{k}:{v}" for k, v in row["counts_after"].items())
        lines.append(f"| `{cid}` | {before} | {after} |")
    return lines


def _per_class_table(comparison: dict[str, Any], reference: dict[str, Any]) -> list[str]:
    header = "| Class | Val support | P1 balanced F1 | " + " | ".join(config.CONDITION_IDS) + " |"
    sep = "|---|---:|---:|" + "|".join(["---:"] * len(config.CONDITION_IDS)) + "|"
    lines = [header, sep]
    for slug in TRAINABLE_SPECIES:
        support = comparison["conditions"][config.CONTROL_ID]["per_class_support"][slug]
        p1 = reference["per_class"][slug]["f1"]
        cells = [f"{comparison['conditions'][cid]['per_class_f1'][slug]:.6f}" for cid in config.CONDITION_IDS]
        lines.append(f"| `{slug}` | {support} | {p1:.6f} | " + " | ".join(cells) + " |")
    return lines


def _gap_table(comparison: dict[str, Any]) -> list[str]:
    lines = ["| Condition | Val macro F1 | Train/val gap |", "|---|---:|---:|"]
    for cid in config.CONDITION_IDS:
        row = comparison["conditions"][cid]
        lines.append(f"| `{cid}` | {_f(row['val_macro_f1'])} | {row['train_val_gap_macro_f1']:.6f} |")
    return lines


def _weakest_confusion(out_dir: Path, weak: list[str]) -> list[str]:
    labels = list(TRAINABLE_SPECIES)
    lines = ["| Class | " + " | ".join(f"{cid} correct/support" for cid in config.CONDITION_IDS) + " |",
             "|---|" + "|".join(["---:"] * len(config.CONDITION_IDS)) + "|"]
    matrices = {
        cid: _read(out_dir / "conditions" / cid / "val_confusion_matrix.json")["matrix"]
        for cid in config.CONDITION_IDS
    }
    for slug in weak:
        index = labels.index(slug)
        cells = []
        for cid in config.CONDITION_IDS:
            matrix = matrices[cid]
            support = sum(matrix[index])
            correct = matrix[index][index]
            cells.append(f"{correct}/{support}")
        lines.append(f"| `{slug}` | " + " | ".join(cells) + " |")
    return lines


def build_report(out_dir: Path, summary: dict[str, Any], git: dict[str, str]) -> str:
    binding = _read(out_dir / "manifest_binding.json")
    comparison = _read(out_dir / "comparison.json")
    checks = _read(out_dir / "phase2_checks.json")
    reference = comparison["phase1_balanced_reference"]
    p1 = _read(config.PHASE1_METRICS)
    p1_per_class = {
        name: {"f1": float(values["f1-score"]), "support": int(values["support"])}
        for name, values in p1["val_report"].items()
        if isinstance(values, dict) and name not in ("macro avg", "weighted avg")
    }
    ac = acceptance_status(checks, comparison)
    weak = list(config.TARGETED_CLASSES) + ["halophila_minor"]
    winner = comparison["winner"]
    wrow = comparison["conditions"][winner]
    recommendation = comparison["recommendation"]

    L: list[str] = []
    add = L.append
    add("# Phase 2 — Class Imbalance")
    add("")
    add("**Status:** REVIEW_REQUIRED  ")
    add(f"**Date:** {summary['finished_at'][:10]}  ")
    add("**Owner:** Agent 2  ")
    add(f"**Branch / commit:** `{git.get('branch', '')}` / `{git.get('commit', '')}`  ")
    add("**Test split:** LOCKED — no test image loaded, featurized, or scored (D-011/D-012).")
    add("")
    add("## Summary")
    add(
        "Five validation-only conditions were run on the frozen Phase 1 manifest with the fixed "
        "RBF SVM (`C=100`, `gamma=0.01`, v3 features, `probability=False`). The control is "
        "`C1_control_none`; `C2_balanced` reproduces the Phase 1 balanced reference."
    )
    add("")
    add(
        f"**Winner:** `{winner}` (val macro F1 {wrow['val_macro_f1']:.6f}, Δ vs control "
        f"{wrow['delta_vs_control_macro_f1']:+.6f}). **Recommendation:** {recommendation}. "
        f"Rule: +{comparison['materiality_threshold']:.3f} absolute validation macro F1, citing "
        f"{comparison['materiality_source']} — proposed default, not approved."
    )
    add("")
    add("## Acceptance criteria (AC-P2-01..07)")
    add("| ID | Status | Evidence |")
    add("|---|---|---|")
    for key, item in ac.items():
        add(f"| {key} | {'MET' if item['met'] else 'NOT_MET'} | {item['evidence']} |")
    add("")
    add(f"All Phase 2 checks pass: **{'PASS' if checks['all_pass'] else 'FAIL'}** "
        f"(`phase2_checks.json`).")
    add("")
    add("## Manifest binding")
    add(f"- Manifest SHA-256: `{binding['observed_manifest_sha256']}` "
        f"(match {binding['manifest_hash_match']})")
    add(f"- Split fingerprint: `{binding['observed_split_fingerprint']}` "
        f"(match {binding['split_fingerprint_match']})")
    add(f"- Counts: train **{binding['counts']['train']}**, val **{binding['counts']['val']}**, "
        f"test **{binding['counts']['test']}** (test rows counted from manifest only)")
    add(f"- Test rows counted: **{binding['test_rows_counted']}**; test rows loaded: "
        f"**{binding['test_rows_loaded']}**")
    add(f"- Ordering replay: {binding['order_replay']['purpose']}; membership authority "
        f"`{binding['order_replay']['membership_authority']}`; match "
        f"{binding['order_replay']['membership_match']}")
    add("")
    add("## Conditions")
    L.extend(_conditions_table(comparison))
    add("")
    add("Phase 1 balanced reference: val accuracy "
        f"{reference['val_accuracy']:.10f}, val macro F1 {reference['val_macro_f1']:.10f}. "
        "`C2_balanced` reproduction: "
        f"|Δ macro F1| = {abs(checks['c2_reproduction']['abs_delta_macro_f1']):.3e}, "
        f"tolerance {checks['c2_reproduction']['tolerance']:.0e} → "
        f"{'PASS' if checks['c2_reproduction']['pass'] else 'FAIL'}.")
    add("")
    add(
        "**Reweighting was a numerical no-op here.** `C1`, `C2`, and `C3` are identical. At the "
        "frozen `C=100, gamma=0.01` the RBF SVM reaches 1.000 training accuracy (hard-margin "
        "regime), so the maximum-margin solution is unchanged by class weights; only data-level "
        "treatments (`C4`, `C5`) changed the fitted model, and both lowered validation macro F1. "
        "This is a property of the frozen hyperparameters, not evidence that reweighting never helps."
    )
    add("")
    add("### Treated class counts")
    L.extend(_counts_table(comparison))
    add("")
    add("## Per-class validation results")
    L.extend(_per_class_table(comparison, {"per_class": p1_per_class}))
    add("")
    add(f"Val macro F1: " + ", ".join(
        f"`{cid}` {comparison['conditions'][cid]['val_macro_f1']:.6f}" for cid in config.CONDITION_IDS
    ) + ".")
    add("")
    add("## Weakest-class confusion changes")
    add("Cells are correct predictions / validation support (confusion-matrix diagonal).")
    L.extend(_weakest_confusion(out_dir, weak))
    add("")
    add("Full matrices: `ml/artifacts/candidates/phase-02/conditions/<condition>/val_confusion_matrix.json`.")
    add("")
    add("## Train/validation gap")
    L.extend(_gap_table(comparison))
    add("")
    add("## Recommendation")
    add(
        f"- Winner by validation macro F1: `{winner}` ({wrow['val_macro_f1']:.6f})."
    )
    add(
        f"- Δ vs `C1_control_none`: {wrow['delta_vs_control_macro_f1']:+.6f}. "
        f"Materiality threshold +{comparison['materiality_threshold']:.3f} → "
        f"**{recommendation}**."
    )
    add(
        f"- Materiality source: **{comparison['materiality_source']}** — OPEN; this is a proposed "
        "default, not an approved gate. Orchestrator approval is required before promotion."
    )
    add("- Selection used validation only. No test metric exists in this phase by design (D-012).")
    add("")
    add("## Test lock and schema decision")
    add(
        "Test remains locked under D-011/D-012. Test rows were counted from the frozen manifest "
        "(245) but no test image was opened, loaded, featurized, or scored."
    )
    add(
        "Phase 2 uses a phase-scoped run-record schema (`schemas/phase2_run_record.schema.json`) "
        "that records `test_access: {accessed: false, decision: \"locked (D-011/D-012)\"}` and "
        "forbids `test_metrics`, `test_accuracy`, `test_report`, and `confusion_matrix_test`. "
        "The Phase 1 schemas were not modified."
    )
    add("")
    add("## Risks and limitations")
    add("- Training accuracy is 1.000 for the fixed SVM; train/validation gap is large, so these models overfit the current features.")
    add("- Because the frozen SVM is in a hard-margin regime, class-weight conditions cannot separate from the control; only data-level interventions are informative at this configuration.")
    add("- `halophila_minor` validation support is tiny (3 photos); its F1 is unstable and not evidence of a trend.")
    add("- `C4_sampling` duplicates minority rows; duplicates can overfit and inflate train metrics.")
    add("- `C5_targeted_aug` adds real-derived copies; it overlaps conceptually with Phase 3 augmentation and must not be read as a Phase 3 result.")
    add("- Near-duplicate cross-split leakage is unaudited beyond Phase 1; D-003 remains open, so absolute scores may be slightly optimistic.")
    add("- Local dataset root only; this is not a Drive-full result (D-004).")
    add("- Eight-class scope; *Thalassia hemprichii* remains held out (D-001).")
    add("")
    add("## Exact commands")
    add("```bat")
    add(r'.\.venv\Scripts\python.exe -m ml.experiments.seagrass_ml.imbalance.run_phase2 '
        r'--data-root "D:\pepot\marinesee\assets\species\Seagrass" '
        r'--manifest ml\artifacts\candidates\phase-01\split_manifest.json '
        r'--out ml\artifacts\candidates\phase-02 --seed 42')
    add(r".\.venv\Scripts\python.exe -m ml.experiments.seagrass_ml.imbalance.run_phase2 --self-test")
    add("```")
    add("")
    add("## Artifact paths")
    add("- Binding: `ml/artifacts/candidates/phase-02/manifest_binding.json`")
    add("- Feature cache (no test): `ml/artifacts/candidates/phase-02/features_cache.npz`")
    add("- Comparison: `ml/artifacts/candidates/phase-02/comparison.json`")
    add("- Checks: `ml/artifacts/candidates/phase-02/phase2_checks.json`")
    add("- Schemas: `ml/experiments/seagrass_ml/imbalance/schemas/phase2_run_record.schema.json`, "
        "`phase2_metrics.schema.json`")
    add("- Per condition: `ml/artifacts/candidates/phase-02/conditions/<condition>/"
        "{run_record.json, metrics.json, val_confusion_matrix.json, model.joblib}`")
    add("- Validation results: `ml/artifacts/candidates/phase-02/schema_validation.json`")
    add("- Handoff / log row: `ml/artifacts/candidates/phase-02/handoff.md`, "
        "`experiment_log_row.md`")
    add("")
    add("## Proposed experiment-log row")
    add("See `ml/artifacts/candidates/phase-02/experiment_log_row.md` (EXPERIMENT_LOG.md was not edited).")
    add("")
    return "\n".join(L)

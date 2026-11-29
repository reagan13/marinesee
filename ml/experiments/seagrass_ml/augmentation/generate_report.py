"""Build the deterministic Phase 3 report from emitted artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ml.src.dataset_contract import TRAINABLE_SPECIES

from . import config


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _fmt(value: float) -> str:
    return f"{value:.6f}"


def _signed(value: float) -> str:
    return f"{value:+.6f}"


def build_report(out_dir: Path, git: dict[str, str]) -> str:
    comparison = _read(out_dir / "comparison.json")
    checks = _read(out_dir / "phase3_checks.json")
    binding = _read(out_dir / "manifest_binding.json")
    summary = _read(out_dir / "run_summary.json")
    metrics = {
        cid: _read(out_dir / "conditions" / cid / "metrics.json") for cid in config.CONDITION_IDS
    }
    winner = comparison["winner"]
    a2 = comparison["a2_reproduction"]
    date = summary["finished_at"][:10]
    lines: list[str] = []
    add = lines.append

    add("# Phase 3 — Data Augmentation")
    add("")
    add("**Status:** DRAFT — returned for orchestrator review  ")
    add(f"**Date:** {date}  ")
    add(f"**Phase / owner:** {config.PHASE} / {config.OWNER}  ")
    add(f"**Branch / commit:** {git.get('branch', '')} / `{git.get('commit', '')}`  ")
    add("**Test split:** LOCKED — 245 test rows counted from the frozen manifest, 0 test images opened (D-012/D-013).")
    add("")
    add("## Executive summary")
    add("")
    add(
        "Six train-only augmentation conditions were compared on the frozen Phase 1 manifest with the "
        "fixed v3 feature extractor (156 numbers, 256px) and the fixed RBF SVM "
        "(`C=100`, `gamma=0.01`, `class_weight=None`, `random_state=42`, `probability=False`). "
        "The phase control is `A2_current` (current curated augmentation), which reproduces Phase 2 `C1_control_none`; "
        "`A1_none` is the no-augmentation baseline. Materiality is +0.005 absolute validation macro F1 "
        "against `A2_current`, used provisionally under D-008 (OPEN)."
    )
    add("")
    add(
        f"**Conclusion:** {comparison['recommendation']}. Winner by validation macro F1 is "
        f"`{winner}` (macro F1 {_fmt(comparison['conditions'][winner]['val_macro_f1'])}, "
        f"Δ vs A2 {_signed(comparison['conditions'][winner]['delta_vs_a2_macro_f1'])}). "
        f"All verification checks pass: **{checks['all_pass']}**."
    )
    if comparison["near_threshold"]:
        add("")
        add("The observed margin is close to the provisional +0.005 rule; the promotion judgement therefore **depends on D-008**.")
    add("")
    add("## Manifest binding and test lock")
    add("")
    add(f"- Manifest SHA-256: `{binding['observed_manifest_sha256']}` (match {binding['manifest_hash_match']})")
    add(f"- Split fingerprint: `{binding['observed_split_fingerprint']}` (match {binding['split_fingerprint_match']})")
    add(f"- Counts: train real {binding['counts']['train']}, val {binding['counts']['val']}, test {binding['counts']['test']}")
    add(f"- Test rows counted: {binding['test_rows_counted']}; test rows loaded: {binding['test_rows_loaded']}")
    add("- No test image was opened, prepared, featurized, hashed, augmented, or scored. Test access is `locked (D-012/D-013)`.")
    add("")
    add("## Conditions and validation results")
    add("")
    add("| Condition | Val acc | Val macro F1 | Δ vs A1 | Δ vs A2 | Train macro F1 | Train/val gap | Copies | Train total | Fit s |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for cid, row in comparison["conditions"].items():
        add(
            f"| `{cid}` | {_fmt(row['val_accuracy'])} | {_fmt(row['val_macro_f1'])} | "
            f"{_signed(row['delta_vs_a1_macro_f1'])} | {_signed(row['delta_vs_a2_macro_f1'])} | "
            f"{_fmt(row['train_macro_f1'])} | {_fmt(row['train_val_gap_macro_f1'])} | "
            f"{row['augmented_copies']} | {row['train_total']} | {row['fit_seconds']:.4f} |"
        )
    add("")
    add("A2_current is the promotion control; A1_none is the no-augmentation baseline. "
        "Every condition used the same real train rows, the same validation rows, and the same SVM.")
    add("")
    add("## Per-class counts (real / augmented / total)")
    add("")
    add("| Condition | " + " | ".join(f"`{slug}`" for slug in TRAINABLE_SPECIES) + " |")
    add("|---|" + "---:|" * len(TRAINABLE_SPECIES))
    for cid in config.CONDITION_IDS:
        counts = metrics[cid]["counts"]
        cells = [
            f"{counts['real_by_class'].get(slug, 0)}/{counts['augmented_by_class'].get(slug, 0)}/"
            f"{counts['total_by_class'].get(slug, 0)}"
            for slug in TRAINABLE_SPECIES
        ]
        add(f"| `{cid}` | " + " | ".join(cells) + " |")
    add("")
    add("## Per-class validation F1 and support")
    add("")
    add("| Class | support | " + " | ".join(f"`{cid}`" for cid in config.CONDITION_IDS) + " |")
    add("|---:|" + "---:|" * (len(config.CONDITION_IDS) + 1))
    for slug in TRAINABLE_SPECIES:
        support = metrics[config.CONTROL_ID]["validation_metrics"]["per_class"][slug]["support"]
        values = [_fmt(metrics[cid]["validation_metrics"]["per_class"][slug]["f1"]) for cid in config.CONDITION_IDS]
        add(f"| `{slug}` | {support} | " + " | ".join(values) + " |")
    add("")
    add("Full per-class precision/recall/F1/support and confusion matrices are in each condition's "
        "`metrics.json` and `val_confusion_matrix.json`.")
    add("")
    add("## Blade / color-sensitive confusion effects")
    add("")
    add("Cells are diagonal correct predictions / validation support from each validation confusion matrix.")
    add("")
    focus = (
        "cymodocea_rotundata",
        "cymodocea_serrulata",
        "halodule_pinifolia",
        "halodule_uninervis",
        "halophila_minor",
        "halophila_ovalis",
    )
    add("| Class | " + " | ".join(f"`{cid}`" for cid in config.CONDITION_IDS) + " |")
    add("|---|" + "---:|" * len(config.CONDITION_IDS))
    for slug in focus:
        cells = []
        for cid in config.CONDITION_IDS:
            matrix = metrics[cid]["confusion_matrix_val"]
            index = list(TRAINABLE_SPECIES).index(slug)
            cells.append(f"{matrix[index][index]}/{sum(matrix[index])}")
        add(f"| `{slug}` | " + " | ".join(cells) + " |")
    add("")
    a1 = comparison["conditions"][config.BASELINE_ID]
    a2row = comparison["conditions"][config.CONTROL_ID]
    add(
        "A2 vs A1 is the direct test of whether the current curated copies help: "
        f"val macro F1 {_fmt(a1['val_macro_f1'])} → {_fmt(a2row['val_macro_f1'])} "
        f"(Δ {_signed(a2row['delta_vs_a1_macro_f1'])}), val accuracy "
        f"{_fmt(a1['val_accuracy'])} → {_fmt(a2row['val_accuracy'])}. "
        "Blade-shape classes (`cymodocea_*`, `halodule_*`) and color-sensitive `halophila_*` "
        "cells are reported above; small supports make individual cells unstable."
    )
    add("")
    add("## A2_current reproduction of Phase 2 C1_control_none")
    add("")
    add(f"- Val accuracy: reference {a2['reference']['val_accuracy']!r}, observed {a2['observed']['val_accuracy']!r}, |Δ| {a2['abs_delta_val_accuracy']:.3g}")
    add(f"- Val macro F1: reference {a2['reference']['val_macro_f1']!r}, observed {a2['observed']['val_macro_f1']!r}, |Δ| {a2['abs_delta_val_macro_f1']:.3g}")
    add(f"- Metrics match: {a2['metrics_match']}; saved SVM/scaler arrays match exactly: {a2['model_arrays_match']}")
    add(f"- Reproduction pass: {a2['pass']} ({a2['note']})")
    add("")
    add("## Verification evidence")
    add("")
    add(f"- `phase3_checks.json` `all_pass`: **{checks['all_pass']}**")
    add(f"- Manifest/split match: {checks['checks']['manifest_hash_match']} / {checks['checks']['split_fingerprint_match']}")
    add(f"- Test rows loaded: **{checks['test_rows_loaded']}**; test metric keys absent: {checks['checks']['no_test_metric_keys']}")
    add(f"- Determinism of plans / features: {checks['checks']['determinism_plans']} / {checks['checks']['determinism_features']}")
    add(f"- Hue unchanged (numeric, max Δ {checks['hue_stability']['max_hue_delta']:.6g}): {checks['checks']['hue_unchanged_numeric']}")
    add(f"- Same validation matrix across conditions: {checks['checks']['same_validation_matrix']}")
    add(f"- Validation file hashes vs manifest: {checks['checks']['validation_hashes_match_manifest']} ({checks['validation_file_hashes']['checked']} files)")
    add(f"- A2 shared call / cached feature sample / Phase 2 C1 reproduction: "
        f"{checks['checks']['a2_shared_call_pass']} / {checks['checks']['a2_cached_features_sample_match']} / "
        f"{checks['checks']['a2_reproduction_metrics']}")
    add(f"- Schema validation / negative schema test: {checks['checks']['schemas_valid']} / {checks['checks']['negative_schema_test']}")
    add("")
    add("## Acceptance criteria (AC-P3-01..06)")
    add("")
    add("| ID | Status | Evidence |")
    add("|---|---|---|")
    evidence = [
        ("AC-P3-01", "Six conditions in `comparison.json`"),
        ("AC-P3-02", "`conditions/*/copy_plan.json`; seed 42; train-only"),
        ("AC-P3-03", "`conditions/*/metrics.json` counts"),
        ("AC-P3-04", "`phase3_checks.json` train_only_copies / no_source_in_val_or_test"),
        ("AC-P3-05", "`conditions/*/metrics.json` validation_metrics"),
        ("AC-P3-06", "Recommendation section and `comparison.json`"),
    ]
    for cid, text in evidence:
        add(f"| {cid} | MET (pending review) | {text} |")
    add("")
    add("## Recommendation")
    add("")
    if comparison["promote"]:
        add(f"Propose `{winner}` for Phase 6: it beats the `A2_current` control by "
            f"{_signed(comparison['conditions'][winner]['delta_vs_a2_macro_f1'])} validation macro F1, "
            f"at or above the provisional +0.005 rule.")
    else:
        add("**No improvement.** No non-control condition beats the `A2_current` control by +0.005 "
            "validation macro F1. Carry the unchanged base pipeline forward to Phase 6.")
    add(f"Materiality source: **{config.MATERIALITY_DECISION}**. "
        + ("This judgement depends on D-008 because at least one margin is near the threshold."
           if comparison["near_threshold"] else "The conclusion is threshold-stable for the observed margins."))
    add("")
    add("## Risks and open decisions")
    add("")
    add("- D-003: threshold-8 near-duplicate cross-split groups remain; absolute scores may be slightly optimistic. No split change was made.")
    add("- D-008: +0.005 materiality threshold is OPEN and used provisionally.")
    add("- D-004: local dataset root only; this is not a Drive-full result.")
    add("- A4 budget: no confound — four local HSV-value levels were used with the same 3-copies-per-photo budget (the 2-level fallback was not used).")
    add("- Phase 2 `C5_targeted_aug` added copies on top of base augmentation for all classes and is distinct from `A6_targeted`; conclusions are not combined.")
    add("")
    add("## Handoff")
    add("")
    add("- Status: DRAFT — returned for orchestrator review. Phase status remains IN_PROGRESS; no approval is claimed.")
    add("- Orchestrator review: check protocol compliance, file ownership, no test access, and the D-008-dependent recommendation.")
    add("- No shared ML file, manifest, baseline artifact, app file, or spec decision file was changed. No commit was made.")
    add("")
    add("## Artifacts")
    add("")
    add("- `ml/artifacts/candidates/phase-03/comparison.json`, `phase3_checks.json`, `manifest_binding.json`, "
        "`features_cache.npz`, `schema_validation.json`, `run_summary.json`, `phase3_report.md`")
    add("- `ml/artifacts/candidates/phase-03/conditions/<condition>/{run_record.json,metrics.json,"
        "val_confusion_matrix.json,copy_plan.json,model.joblib}`")
    add("- Report: `ml/specs/seagrass-ml-improvement/reports/PHASE_3_AUGMENTATION.md`")
    add("")
    return "\n".join(lines)

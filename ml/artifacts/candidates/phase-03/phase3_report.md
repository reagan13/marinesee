# Phase 3 — Data Augmentation

**Status:** APPROVED (orchestrator) — 19 Nov 2026  
**Date:** 19 Nov 2026 (local; run timestamps UTC 2026-11-18)  
**Phase / owner:** phase-03-augmentation / Agent 3  
**Branch / commit:** main / `4189a49a41b99ce345230cfa720020f7aa4654d8`  
**Test split:** LOCKED — 245 test rows counted from the frozen manifest, 0 test images opened (D-012/D-013).

## Executive summary

Six train-only augmentation conditions were compared on the frozen Phase 1 manifest with the fixed v3 feature extractor (156 numbers, 256px) and the fixed RBF SVM (`C=100`, `gamma=0.01`, `class_weight=None`, `random_state=42`, `probability=False`). The phase control is `A2_current` (current curated augmentation), which reproduces Phase 2 `C1_control_none`; `A1_none` is the no-augmentation baseline. Materiality is +0.005 absolute validation macro F1 against `A2_current`, used provisionally under D-008 (OPEN).

**Conclusion:** no improvement (no non-control condition beats A2_current by +0.005). Winner by validation macro F1 is `A2_current` (macro F1 0.474437, Δ vs A2 +0.000000). Current curated augmentation is materially better than no augmentation (`A2_current` vs `A1_none`: Δ +0.070302 macro F1), but no tested alternative improves on the current policy. All verification checks pass: **True**.

## Manifest binding and test lock

- Manifest SHA-256: `6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8` (match True)
- Split fingerprint: `54502bc7fa7bac17ad75086fa685477cab1cd1489d36946451ea473f741127cf` (match True)
- Counts: train real 1142, val 245, test 245
- Test rows counted: 245; test rows loaded: 0
- Test file hashes were not recomputed because test images were not opened; the frozen manifest SHA-256 and split fingerprint bind the recorded test rows. Validation file hashes were recomputed and match 245/245.
- No test image was opened, prepared, featurized, hashed, augmented, or scored. Test access is `locked (D-012/D-013)`.

## Conditions and validation results

| Condition | Val acc | Val macro F1 | Δ vs A1 | Δ vs A2 | Train macro F1 | Train/val gap | Copies | Train total | Fit s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `A1_none` | 0.514286 | 0.404136 | +0.000000 | -0.070302 | 1.000000 | 0.595864 | 0 | 1142 | 0.1616 |
| `A2_current` | 0.538776 | 0.474437 | +0.070302 | +0.000000 | 1.000000 | 0.525563 | 525 | 1667 | 0.2761 |
| `A3_geometric` | 0.510204 | 0.449739 | +0.045603 | -0.024698 | 1.000000 | 0.550261 | 525 | 1667 | 0.2821 |
| `A4_photometric` | 0.518367 | 0.401582 | -0.002554 | -0.072856 | 1.000000 | 0.598418 | 525 | 1667 | 0.2706 |
| `A5_combined` | 0.510204 | 0.457537 | +0.053401 | -0.016901 | 1.000000 | 0.542463 | 525 | 1667 | 0.2486 |
| `A6_targeted` | 0.538776 | 0.468406 | +0.064271 | -0.006031 | 1.000000 | 0.531594 | 586 | 1728 | 0.3115 |

A2_current is the promotion control; A1_none is the no-augmentation baseline. Every condition used the same real train rows, the same validation rows, and the same SVM.

## Per-class counts (real / augmented / total)

| Condition | `cymodocea_rotundata` | `cymodocea_serrulata` | `enhalus_acoroides` | `halodule_pinifolia` | `halodule_uninervis` | `halophila_minor` | `halophila_ovalis` | `syringodium_isoetifolium` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `A1_none` | 104/0/104 | 58/0/58 | 280/0/280 | 53/0/53 | 243/0/243 | 16/0/16 | 280/0/280 | 108/0/108 |
| `A2_current` | 104/96/200 | 58/142/200 | 280/0/280 | 53/147/200 | 243/0/243 | 16/48/64 | 280/0/280 | 108/92/200 |
| `A3_geometric` | 104/96/200 | 58/142/200 | 280/0/280 | 53/147/200 | 243/0/243 | 16/48/64 | 280/0/280 | 108/92/200 |
| `A4_photometric` | 104/96/200 | 58/142/200 | 280/0/280 | 53/147/200 | 243/0/243 | 16/48/64 | 280/0/280 | 108/92/200 |
| `A5_combined` | 104/96/200 | 58/142/200 | 280/0/280 | 53/147/200 | 243/0/243 | 16/48/64 | 280/0/280 | 108/92/200 |
| `A6_targeted` | 104/196/300 | 58/174/232 | 280/0/280 | 53/159/212 | 243/57/300 | 16/0/16 | 280/0/280 | 108/0/108 |

`A6_targeted` reached the 300 target for `cymodocea_rotundata` and `halodule_uninervis`. `cymodocea_serrulata` (232) and `halodule_pinifolia` (212) are capped by the 3-copies-per-photo limit; the reachability flags are in `A6_targeted/run_record.json`.

## Per-class validation F1 and support

| Class | support | `A1_none` | `A2_current` | `A3_geometric` | `A4_photometric` | `A5_combined` | `A6_targeted` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `cymodocea_rotundata` | 23 | 0.222222 | 0.285714 | 0.210526 | 0.210526 | 0.222222 | 0.228571 |
| `cymodocea_serrulata` | 13 | 0.434783 | 0.461538 | 0.434783 | 0.384615 | 0.461538 | 0.444444 |
| `enhalus_acoroides` | 60 | 0.687500 | 0.708661 | 0.687500 | 0.714286 | 0.687500 | 0.718750 |
| `halodule_pinifolia` | 11 | 0.333333 | 0.235294 | 0.235294 | 0.315789 | 0.300000 | 0.235294 |
| `halodule_uninervis` | 52 | 0.396552 | 0.444444 | 0.421053 | 0.410714 | 0.385965 | 0.452174 |
| `halophila_minor` | 3 | 0.000000 | 0.500000 | 0.500000 | 0.000000 | 0.500000 | 0.500000 |
| `halophila_ovalis` | 60 | 0.550000 | 0.564103 | 0.525424 | 0.551724 | 0.561404 | 0.559322 |
| `syringodium_isoetifolium` | 23 | 0.608696 | 0.595745 | 0.583333 | 0.625000 | 0.541667 | 0.608696 |

Full per-class precision/recall/F1/support and confusion matrices are in each condition's `metrics.json` and `val_confusion_matrix.json`.

## Blade / color-sensitive confusion effects

Cells are diagonal correct predictions / validation support from each validation confusion matrix.

| Class | `A1_none` | `A2_current` | `A3_geometric` | `A4_photometric` | `A5_combined` | `A6_targeted` |
|---|---:|---:|---:|---:|---:|---:|
| `cymodocea_rotundata` | 4/23 | 5/23 | 4/23 | 4/23 | 4/23 | 4/23 |
| `cymodocea_serrulata` | 5/13 | 6/13 | 5/13 | 5/13 | 6/13 | 6/13 |
| `halodule_pinifolia` | 3/11 | 2/11 | 2/11 | 3/11 | 3/11 | 2/11 |
| `halodule_uninervis` | 23/52 | 26/52 | 24/52 | 23/52 | 22/52 | 26/52 |
| `halophila_minor` | 0/3 | 1/3 | 1/3 | 0/3 | 1/3 | 1/3 |
| `halophila_ovalis` | 33/60 | 33/60 | 31/60 | 32/60 | 32/60 | 33/60 |

A2 vs A1 is the direct test of whether the current curated copies help: val macro F1 0.404136 → 0.474437 (Δ +0.070302), val accuracy 0.514286 → 0.538776. Blade-shape classes (`cymodocea_*`, `halodule_*`) and color-sensitive `halophila_*` cells are reported above; small supports make individual cells unstable.

## A2_current reproduction of Phase 2 C1_control_none

- Val accuracy: reference 0.5387755102040817, observed 0.5387755102040817, |Δ| 0
- Val macro F1: reference 0.47443749645258915, observed 0.47443749645258915, |Δ| 0
- Metrics match: True; saved SVM/scaler arrays match exactly: True
- Reproduction pass: True (Model arrays compared exactly; same sklearn version and cached train features.)

## Verification evidence

- `phase3_checks.json` `all_pass`: **True**
- Manifest/split match: True / True
- Test rows loaded: **0**; test metric keys absent: True
- Determinism of copy plans / feature sample: True / True
- No hue transform; numeric hue drift from uint8 quantization max Δ 0.0238 (check threshold 0.05): True
- Same validation matrix across conditions: True
- Validation file hashes vs manifest: True (245 files)
- A2 shared call / cached feature sample / Phase 2 C1 reproduction: True / True / True
- Schema validation / negative schema test: True / True

## Acceptance criteria (AC-P3-01..06)

| ID | Status | Evidence |
|---|---|---|
| AC-P3-01 | MET | Six conditions in `comparison.json` |
| AC-P3-02 | MET | `conditions/*/copy_plan.json`; seed 42; train-only |
| AC-P3-03 | MET | `conditions/*/metrics.json` counts; A6 reachability flags in its run record |
| AC-P3-04 | MET | `phase3_checks.json` train_only_copies / no_source_in_val_or_test |
| AC-P3-05 | MET | `conditions/*/metrics.json` validation_metrics |
| AC-P3-06 | MET | Recommendation section and `comparison.json` |

## Recommendation

**No improvement.** No non-control condition beats the `A2_current` control by +0.005 validation macro F1. Current curated augmentation is justified against `A1_none` (+0.070302 macro F1) but is not improved by any tested alternative. Carry `A2_current` forward as the augmentation control for Phases 4–5; Phase 6 scores the final selected model once.
Materiality source: **D-008 (OPEN, provisional)**. The conclusion is threshold-stable for the observed margins.

## Risks and open decisions

- D-003: threshold-8 near-duplicate cross-split groups remain; absolute scores may be slightly optimistic. No split change was made.
- D-008: +0.005 materiality threshold is OPEN and used provisionally.
- D-004: local dataset root only; this is not a Drive-full result.
- A4 budget: no confound — four local HSV-value levels were used with the same 3-copies-per-photo budget (the 2-level fallback was not used).
- A6 target: 300 was reachable for `cymodocea_rotundata` and `halodule_uninervis`; `cymodocea_serrulata` (232) and `halodule_pinifolia` (212) are capped by the 3-copies-per-photo limit. The capped conditions are reported, not silently dropped.
- Rotation fill: the shared `_rotated` uses the median border color; A3/A5 use that shared fill policy. Shape-sensitive classes remain weak.
- Hue: no hue transform; local brightness scales HSV value only. RGB quantization can shift hue by up to 0.0238 (check threshold 0.05); color-sensitive classes are reported.
- Phase 2 `C5_targeted_aug` added copies on top of base augmentation for all classes and is distinct from `A6_targeted`; conclusions are not combined.

## Handoff

- Status: APPROVED (orchestrator) — 19 Nov 2026. Phase status is APPROVED (no improvement). Run records intentionally remain `COMPLETE (pending review)` because the Phase 3 schema rejects self-approval.
- Orchestrator review completed: protocol compliance, file ownership, no test access, and the D-008-dependent recommendation were checked.
- No shared ML file, manifest, baseline artifact, app file, or decision file was changed; only Phase 3 code/artifacts, this report, and the experiment log were added or updated. No commit was made.

## Artifacts

- `ml/artifacts/candidates/phase-03/comparison.json`, `phase3_checks.json`, `manifest_binding.json`, `features_cache.npz`, `schema_validation.json`, `run_summary.json`, `phase3_report.md`
- `ml/artifacts/candidates/phase-03/conditions/<condition>/{run_record.json,metrics.json,val_confusion_matrix.json,copy_plan.json,model.joblib}`
- Report: `ml/specs/seagrass-ml-improvement/reports/PHASE_3_AUGMENTATION.md`

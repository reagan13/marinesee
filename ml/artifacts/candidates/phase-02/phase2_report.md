# Phase 2 — Class Imbalance

**Status:** APPROVED (orchestrator) — 19 Nov 2026  
**Date:** 2026-11-19 (local; run timestamps UTC 2026-11-18)  
**Owner:** Agent 2  
**Branch / commit:** `main` / `4189a49a41b99ce345230cfa720020f7aa4654d8`  
**Test split:** LOCKED — no test image loaded, featurized, or scored (D-011/D-012).

## Summary
Five validation-only conditions were run on the frozen Phase 1 manifest with the fixed RBF SVM (`C=100`, `gamma=0.01`, v3 features, `probability=False`). The control is `C1_control_none`; `C2_balanced` reproduces the Phase 1 balanced reference.

**Winner:** `C1_control_none` (val macro F1 0.474437, Δ vs control +0.000000). **Recommendation:** no improvement (winner does not beat control by +0.005). Rule: +0.005 absolute validation macro F1, citing D-008 (OPEN, proposed default) — proposed default, not approved. No treatment beat the control, so the no-improvement conclusion is threshold-independent.

## Acceptance criteria (AC-P2-01..07)
| ID | Status | Evidence |
|---|---|---|
| AC-P2-01 | MET | `ml/artifacts/candidates/phase-02/manifest_binding.json` |
| AC-P2-02 | MET | `ml/artifacts/candidates/phase-02/comparison.json` (C1..C5) |
| AC-P2-03 | MET | `ml/artifacts/candidates/phase-02/phase2_checks.json` |
| AC-P2-04 | MET | `ml/artifacts/candidates/phase-02/conditions/*/metrics.json` |
| AC-P2-05 | MET | `ml/artifacts/candidates/phase-02/comparison.json` |
| AC-P2-06 | MET | `ml/artifacts/candidates/phase-02/conditions/*/run_record.json`, `schema_validation.json` |
| AC-P2-07 | MET | Recommendation section below and `comparison.json` |

All Phase 2 checks pass: **PASS** (`phase2_checks.json`).

## Manifest binding
- Manifest SHA-256: `6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8` (match True)
- Split fingerprint: `54502bc7fa7bac17ad75086fa685477cab1cd1489d36946451ea473f741127cf` (match True)
- Counts: train **1142**, val **245**, test **245** (test rows counted from manifest only)
- Test rows counted: **245**; test rows loaded: **0**
- Ordering replay: recover Phase 1 train order so base augmentation reproduces exactly; membership authority `frozen manifest`; match True

## Conditions
| Condition | Val acc | Val macro F1 | Δ vs control | Δ vs P1 balanced | Treated rows | Fit s |
|---|---:|---:|---:|---:|---:|---:|
| `C1_control_none` | 0.538776 | 0.474437 | +0.000000 | +0.000000 | 1667 | 0.2463 |
| `C2_balanced` | 0.538776 | 0.474437 | +0.000000 | +0.000000 | 1667 | 0.2633 |
| `C3_weight_sqrt` | 0.538776 | 0.474437 | +0.000000 | +0.000000 | 1667 | 0.2413 |
| `C4_sampling` | 0.477551 | 0.424962 | -0.049476 | -0.049476 | 1600 | 0.1930 |
| `C5_targeted_aug` | 0.530612 | 0.461707 | -0.012731 | -0.012731 | 2024 | 0.3037 |

Phase 1 balanced reference: val accuracy 0.5387755102, val macro F1 0.4744374965. `C2_balanced` reproduction: |Δ macro F1| = 0.000e+00, tolerance 1e-06 → PASS.

**Reweighting was a numerical no-op here.** `C1`, `C2`, and `C3` are identical. At the frozen `C=100, gamma=0.01` the RBF SVM reaches 1.000 training accuracy (hard-margin regime), so the maximum-margin solution is unchanged by class weights; only data-level treatments (`C4`, `C5`) changed the fitted model, and both lowered validation macro F1. A direct comparison of the saved models confirms identical support vectors, dual coefficients, and intercepts (1,527 support vectors). This is a property of the frozen hyperparameters, not evidence that reweighting never helps.

### Treated class counts
| Condition | Before per class | After per class |
|---|---|---|
| `C1_control_none` | cymodocea_rotundata:200, cymodocea_serrulata:200, enhalus_acoroides:280, halodule_pinifolia:200, halodule_uninervis:243, halophila_minor:64, halophila_ovalis:280, syringodium_isoetifolium:200 | cymodocea_rotundata:200, cymodocea_serrulata:200, enhalus_acoroides:280, halodule_pinifolia:200, halodule_uninervis:243, halophila_minor:64, halophila_ovalis:280, syringodium_isoetifolium:200 |
| `C2_balanced` | cymodocea_rotundata:200, cymodocea_serrulata:200, enhalus_acoroides:280, halodule_pinifolia:200, halodule_uninervis:243, halophila_minor:64, halophila_ovalis:280, syringodium_isoetifolium:200 | cymodocea_rotundata:200, cymodocea_serrulata:200, enhalus_acoroides:280, halodule_pinifolia:200, halodule_uninervis:243, halophila_minor:64, halophila_ovalis:280, syringodium_isoetifolium:200 |
| `C3_weight_sqrt` | cymodocea_rotundata:200, cymodocea_serrulata:200, enhalus_acoroides:280, halodule_pinifolia:200, halodule_uninervis:243, halophila_minor:64, halophila_ovalis:280, syringodium_isoetifolium:200 | cymodocea_rotundata:200, cymodocea_serrulata:200, enhalus_acoroides:280, halodule_pinifolia:200, halodule_uninervis:243, halophila_minor:64, halophila_ovalis:280, syringodium_isoetifolium:200 |
| `C4_sampling` | cymodocea_rotundata:200, cymodocea_serrulata:200, enhalus_acoroides:280, halodule_pinifolia:200, halodule_uninervis:243, halophila_minor:64, halophila_ovalis:280, syringodium_isoetifolium:200 | cymodocea_rotundata:200, cymodocea_serrulata:200, enhalus_acoroides:200, halodule_pinifolia:200, halodule_uninervis:200, halophila_minor:200, halophila_ovalis:200, syringodium_isoetifolium:200 |
| `C5_targeted_aug` | cymodocea_rotundata:200, cymodocea_serrulata:200, enhalus_acoroides:280, halodule_pinifolia:200, halodule_uninervis:243, halophila_minor:64, halophila_ovalis:280, syringodium_isoetifolium:200 | cymodocea_rotundata:300, cymodocea_serrulata:300, enhalus_acoroides:280, halodule_pinifolia:300, halodule_uninervis:300, halophila_minor:64, halophila_ovalis:280, syringodium_isoetifolium:200 |

## Per-class validation results
| Class | Val support | P1 balanced F1 | C1_control_none | C2_balanced | C3_weight_sqrt | C4_sampling | C5_targeted_aug |
|---|---:|---:|---:|---:|---:|---:|---:|
| `cymodocea_rotundata` | 23 | 0.285714 | 0.285714 | 0.285714 | 0.285714 | 0.235294 | 0.277778 |
| `cymodocea_serrulata` | 13 | 0.461538 | 0.461538 | 0.461538 | 0.461538 | 0.444444 | 0.400000 |
| `enhalus_acoroides` | 60 | 0.708661 | 0.708661 | 0.708661 | 0.708661 | 0.610169 | 0.714286 |
| `halodule_pinifolia` | 11 | 0.235294 | 0.235294 | 0.235294 | 0.235294 | 0.250000 | 0.235294 |
| `halodule_uninervis` | 52 | 0.444444 | 0.444444 | 0.444444 | 0.444444 | 0.355932 | 0.436975 |
| `halophila_minor` | 3 | 0.500000 | 0.500000 | 0.500000 | 0.500000 | 0.400000 | 0.500000 |
| `halophila_ovalis` | 60 | 0.564103 | 0.564103 | 0.564103 | 0.564103 | 0.537815 | 0.564103 |
| `syringodium_isoetifolium` | 23 | 0.595745 | 0.595745 | 0.595745 | 0.595745 | 0.566038 | 0.565217 |

Val macro F1: `C1_control_none` 0.474437, `C2_balanced` 0.474437, `C3_weight_sqrt` 0.474437, `C4_sampling` 0.424962, `C5_targeted_aug` 0.461707.

## Weakest-class confusion changes
Cells are correct predictions / validation support (confusion-matrix diagonal).
| Class | C1_control_none correct/support | C2_balanced correct/support | C3_weight_sqrt correct/support | C4_sampling correct/support | C5_targeted_aug correct/support |
|---|---:|---:|---:|---:|---:|
| `cymodocea_rotundata` | 5/23 | 5/23 | 5/23 | 4/23 | 5/23 |
| `cymodocea_serrulata` | 6/13 | 6/13 | 6/13 | 6/13 | 5/13 |
| `halodule_pinifolia` | 2/11 | 2/11 | 2/11 | 2/11 | 2/11 |
| `halodule_uninervis` | 26/52 | 26/52 | 26/52 | 21/52 | 26/52 |
| `halophila_minor` | 1/3 | 1/3 | 1/3 | 1/3 | 1/3 |

Full matrices: `ml/artifacts/candidates/phase-02/conditions/<condition>/val_confusion_matrix.json`.

## Train/validation gap
| Condition | Val macro F1 | Train/val gap |
|---|---:|---:|
| `C1_control_none` | 0.474437 | 0.525563 |
| `C2_balanced` | 0.474437 | 0.525563 |
| `C3_weight_sqrt` | 0.474437 | 0.525563 |
| `C4_sampling` | 0.424962 | 0.575038 |
| `C5_targeted_aug` | 0.461707 | 0.538293 |

## Recommendation
- Winner by validation macro F1: `C1_control_none` (0.474437).
- Δ vs `C1_control_none`: +0.000000. Materiality threshold +0.005 → **no improvement (winner does not beat control by +0.005)**.
- Materiality source: **D-008 (OPEN, proposed default)** — OPEN; this is a proposed default, not an approved gate. Orchestrator approval is required before promotion.
- Selection used validation only. No test metric exists in this phase by design (D-012).
- **Phase 6 handoff:** do not promote `C4_sampling` or `C5_targeted_aug`; carry the control/base pipeline forward. Revisit class weighting in Phase 5 only if the SVM leaves the hard-margin regime.

## Test lock and schema decision
Test remains locked under D-011/D-012. Test rows were counted from the frozen manifest (245) but no test image was opened, loaded, featurized, or scored.
D-012 was accepted by the orchestrator on 19 Nov 2026. Phase 2 uses a phase-scoped run-record schema (`schemas/phase2_run_record.schema.json`) that records `test_access: {accessed: false, decision: "locked (D-011/D-012)"}` and forbids `test_metrics`, `test_accuracy`, `test_report`, and `confusion_matrix_test`. The Phase 1 schemas were not modified.

## Risks and limitations
- Training accuracy is 1.000 for the fixed SVM; train/validation gap is large, so these models overfit the current features.
- Because the frozen SVM is in a hard-margin regime, class-weight conditions cannot separate from the control; only data-level interventions are informative at this configuration.
- `halophila_minor` validation support is tiny (3 photos); its F1 is unstable and not evidence of a trend.
- `C4_sampling` duplicates minority rows; duplicates can overfit and inflate train metrics.
- `C5_targeted_aug` adds real-derived copies; it overlaps conceptually with Phase 3 augmentation and must not be read as a Phase 3 result.
- Phase 1 threshold-8 near-duplicate audit found 5 cross-split groups (10 items); D-003 remains open, so absolute scores may be slightly optimistic.
- Local dataset root only; this is not a Drive-full result (D-004).
- Eight-class scope; *Thalassia hemprichii* remains held out (D-001).

## Exact commands
```bat
.\.venv\Scripts\python.exe -m ml.experiments.seagrass_ml.imbalance.run_phase2 --data-root "D:\pepot\marinesee\assets\species\Seagrass" --manifest ml\artifacts\candidates\phase-01\split_manifest.json --out ml\artifacts\candidates\phase-02 --seed 42
.\.venv\Scripts\python.exe -m ml.experiments.seagrass_ml.imbalance.run_phase2 --self-test
```

## Artifact paths
- Binding: `ml/artifacts/candidates/phase-02/manifest_binding.json`
- Feature cache (no test): `ml/artifacts/candidates/phase-02/features_cache.npz`
- Comparison: `ml/artifacts/candidates/phase-02/comparison.json`
- Checks: `ml/artifacts/candidates/phase-02/phase2_checks.json`
- Schemas: `ml/experiments/seagrass_ml/imbalance/schemas/phase2_run_record.schema.json`, `phase2_metrics.schema.json`
- Per condition: `ml/artifacts/candidates/phase-02/conditions/<condition>/{run_record.json, metrics.json, val_confusion_matrix.json, model.joblib}`
- Validation results: `ml/artifacts/candidates/phase-02/schema_validation.json`
- Handoff / log row: `ml/artifacts/candidates/phase-02/handoff.md`, `experiment_log_row.md`

## Proposed experiment-log row
Applied to `reports/EXPERIMENT_LOG.md` on 2026-11-19. Source rows: `ml/artifacts/candidates/phase-02/experiment_log_row.md`.

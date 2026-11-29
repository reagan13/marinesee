 Experiment Log

**Status:** Phase 1 APPROVED; Phase 2 APPROVED (no improvement, 19 Nov 2026); Phase 3 APPROVED (no improvement, 19 Nov 2026); Phase 4 APPROVED (no improvement, 19 Nov 2026); Phase 5 APPROVED (no improvement, 19 Nov 2026 via D-016); Phase 6 APPROVED (official test scored once, 19 Nov 2026 via D-018/D-019; 85% UNMET); Phase 7 REVIEW_REQUIRED (v3 packaged and validated, 19 Nov 2026; no retune, no rerun; 85% UNMET).  
**Rule:** Every row needs a run record and artifact path. Unverified numbers are
not allowed.

## Recorded baseline (historical, not a new run)

| Field | Value |
|-------|-------|
| Experiment ID | BASE-20261106 |
| Run ID | `20261106T172238348Z-svm` |
| Phase | Baseline reference |
| Owner | Prior local run |
| Date | 2026-11-06 |
| Runtime | Local CPU |
| Data root | `assets/species/Seagrass` |
| Seed | 42 |
| Feature | v3, 156 |
| SVM | RBF, `C=100`, `gamma=0.01`, balanced |
| Listed / kept / skipped | 2,175 / 2,058 / 117 |
| Duplicates dropped | 11 |
| Real train / augmented train | 1,142 / 1,667 |
| Validation / test | 245 / 245 |
| Val accuracy / macro F1 | 0.5388 / 0.4744 |
| Test accuracy / macro F1 | 0.4939 / 0.4059 |
| Threshold / accepted test | 0.44 / 0.600 at 0.592 coverage |
| 85% met? | No |
| Record | `ml/artifacts/runs/20261106T172238348Z-svm/record.md` |

## Phase status

| Phase | Owner | Status | Review | Evidence |
|-------|-------|--------|--------|----------|
| 1 Baseline | Agent 1 | APPROVED | Orchestrator 2026-11-18 | `phases/phase-01-baseline/`; `ml/artifacts/candidates/phase-01/` |
| 2 Imbalance | Agent 2 | APPROVED (no improvement) | Orchestrator 2026-11-19 | `phases/phase-02-imbalance/`; `ml/artifacts/candidates/phase-02/` |
| 3 Augmentation | Agent 3 | APPROVED (no improvement) | Orchestrator 2026-11-19 | `phases/phase-03-augmentation/`; `ml/artifacts/candidates/phase-03/` |
| 4 Features | Agent 4 | APPROVED (no improvement) | Orchestrator 2026-11-19 (D-015) | `phases/phase-04-feature-engineering/`; `ml/artifacts/candidates/phase-04/` |
| 5 SVM | Agent 5 | APPROVED | Approved 2026-11-19 (D-016); no improvement | `phases/phase-05-svm-optimization/`; `ml/artifacts/candidates/phase-05/` |
| 6 Evaluation | Agent 6 | APPROVED | Approved 2026-11-19 (D-019); official test scored once (D-018); 85% UNMET | `phases/phase-06-evaluation/`; `ml/artifacts/candidates/phase-06/`; `ml/artifacts/candidates/phase-06/official_test/` |
| 7 Integration | Agent 7 | REVIEW_REQUIRED | Submitted 2026-11-19; v3 packaged and validated (D-020); no retune or test rerun | `phases/phase-07-integration/`; `ml/artifacts/v3/`; `reports/PHASE_7_INTEGRATION.md` |

## New experiments

| Experiment ID | Phase | Owner | Date | Commit | Changed factor | Val macro F1 | Val acc | Test (if authorized) | Status | Record |
|---------------|-------|-------|------|--------|----------------|-------------:|--------:|----------------------|--------|--------|
| PHASE01-BASE-REPRO-20261118 | 1 | Agent 1 | 2026-11-18 | `4189a49a41b99ce345230cfa720020f7aa4654d8` | none (baseline reproduction/freeze) | 0.4744 | 0.5388 | 0.4939 / 0.4057 (D-010) | APPROVED | `ml/artifacts/candidates/phase-01/run_record.json` |
| P2-C1_control_none | 2 | Agent 2 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | none (control: base augmentation, class_weight=None) | 0.474437 | 0.538776 | n/a — locked (D-011/D-012) | APPROVED | `ml/artifacts/candidates/phase-02/conditions/C1_control_none/run_record.json` |
| P2-C2_balanced | 2 | Agent 2 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | class_weight="balanced" (Phase 1 reference) | 0.474437 | 0.538776 | n/a — locked (D-011/D-012) | APPROVED | `ml/artifacts/candidates/phase-02/conditions/C2_balanced/run_record.json` |
| P2-C3_weight_sqrt | 2 | Agent 2 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | sqrt class weights normalized to mean 1.0 | 0.474437 | 0.538776 | n/a — locked (D-011/D-012) | APPROVED | `ml/artifacts/candidates/phase-02/conditions/C3_weight_sqrt/run_record.json` |
| P2-C4_sampling | 2 | Agent 2 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | train-only deterministic resampling to 200 per class | 0.424962 | 0.477551 | n/a — locked (D-011/D-012) | APPROVED | `ml/artifacts/candidates/phase-02/conditions/C4_sampling/run_record.json` |
| P2-C5_targeted_aug | 2 | Agent 2 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | targeted train-only augmentation to 300 items for weak classes | 0.461707 | 0.530612 | n/a — locked (D-011/D-012) | APPROVED | `ml/artifacts/candidates/phase-02/conditions/C5_targeted_aug/run_record.json` |
| P3-A1_none | 3 | Agent 3 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | no augmentation (real train only) | 0.404136 | 0.514286 | n/a — locked (D-012/D-013) | APPROVED | `ml/artifacts/candidates/phase-03/conditions/A1_none/run_record.json` |
| P3-A2_current | 3 | Agent 3 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | current curated augmentation, class_weight=None (phase control) | 0.474437 | 0.538776 | n/a — locked (D-012/D-013) | APPROVED | `ml/artifacts/candidates/phase-03/conditions/A2_current/run_record.json` |
| P3-A3_geometric | 3 | Agent 3 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | geometric-only copies with the current assignment/stop | 0.449739 | 0.510204 | n/a — locked (D-012/D-013) | APPROVED | `ml/artifacts/candidates/phase-03/conditions/A3_geometric/run_record.json` |
| P3-A4_photometric | 3 | Agent 3 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | brightness-only copies with the current assignment/stop | 0.401582 | 0.518367 | n/a — locked (D-012/D-013) | APPROVED | `ml/artifacts/candidates/phase-03/conditions/A4_photometric/run_record.json` |
| P3-A5_combined | 3 | Agent 3 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | controlled 2:1 geometric:photometric composition | 0.457537 | 0.510204 | n/a — locked (D-012/D-013) | APPROVED | `ml/artifacts/candidates/phase-03/conditions/A5_combined/run_record.json` |
| P3-A6_targeted | 3 | Agent 3 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | weak-class-only augmentation to 300 total from real images | 0.468406 | 0.538776 | n/a — locked (D-012/D-013) | APPROVED | `ml/artifacts/candidates/phase-03/conditions/A6_targeted/run_record.json` |
| P4-F0_v3_control | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | none (control: A2_current augmentation, v3 features) | 0.474437 | 0.538776 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F0_v3_control/run_record.json` |
| P4-F1_color_only | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | color features only | 0.362131 | 0.379592 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F1_color_only/run_record.json` |
| P4-F2_texture_only | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | texture features only | 0.242424 | 0.346939 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F2_texture_only/run_record.json` |
| P4-F3_shape_only | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | shape features only | 0.312142 | 0.342857 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F3_shape_only/run_record.json` |
| P4-F4_no_color | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | color removed | 0.282365 | 0.367347 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F4_no_color/run_record.json` |
| P4-F5_no_texture | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | texture removed | 0.427675 | 0.469388 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F5_no_texture/run_record.json` |
| P4-F6_no_shape | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | shape removed | 0.386366 | 0.432653 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F6_no_shape/run_record.json` |
| P4-F7_morph_v4 | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | eight morphology features appended | 0.464267 | 0.530612 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F7_morph_v4/run_record.json` |
| P4-F8_masked_bg_v3 | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | non-plant pixels masked before v3 extraction | 0.432947 | 0.461224 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F8_masked_bg_v3/run_record.json` |
| P4-F9_select64_v3 | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | 64 of 156 v3 features selected | 0.346070 | 0.448980 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F9_select64_v3/run_record.json` |
| P4-F10_pca32_v3 | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | 32 principal components of the v3 vector | 0.352938 | 0.424490 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F10_pca32_v3/run_record.json` |
| P4-F11_morph_select64_v4 | 4 | Agent 4 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | v4 morphology plus 64 selected features | 0.352410 | 0.428571 | n/a — locked (D-012/D-014) | APPROVED | `ml/artifacts/candidates/phase-04/conditions/F11_morph_select64_v4/run_record.json` |
| P5-S0_control_rbf_C100_g0.01_none | 5 | Agent 5 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | none (control: v3, A2_current, RBF C=100, gamma=0.01) | 0.474437 | 0.538776 | n/a — locked (D-012/D-015) | APPROVED (D-016) | `ml/artifacts/candidates/phase-05/conditions/S0_control_rbf_C100_g0.01_none/run_record.json` |
| P5-RBF_C100_g0.01_balanced | 5 | Agent 5 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | RBF C=100, gamma=0.01, class_weight=balanced | 0.474437 | 0.538776 | n/a — locked (D-012/D-015) | APPROVED (D-016) | `ml/artifacts/candidates/phase-05/conditions/RBF_C100_g0.01_balanced/run_record.json` |
| P5-LIN_C0.01_balanced | 5 | Agent 5 | 2026-11-18 (UTC) | `4189a49a41b99ce345230cfa720020f7aa4654d8` | linear kernel C=0.01, class_weight=balanced | 0.343525 | 0.416327 | n/a — locked (D-012/D-015) | APPROVED (D-016) | `ml/artifacts/candidates/phase-05/conditions/LIN_C0.01_balanced/run_record.json` |
| PHASE06-OFFICIAL-20261119 | 6 | Agent 6 | 2026-11-19 | `4189a49a41b99ce345230cfa720020f7aa4654d8` | none (frozen P5 control; official test scored once) | 0.474437 | 0.538776 | 0.493878 / 0.405690; accepted 0.600000 @ 0.591837 (85% UNMET) | APPROVED (D-019) | `ml/artifacts/candidates/phase-06/official_test/official_metrics.json` |
| PHASE07-PACKAGE-20261119 | 7 | Agent 7 | 2026-11-19 | `4189a49a41b99ce345230cfa720020f7aa4654d8` | none (v3 packaging; same frozen model, v2 remains default) | 0.474437 | 0.538776 | 0.493878 / 0.405690; accepted 0.600000 @ 0.591837 (85% UNMET) | REVIEW_REQUIRED | `ml/artifacts/v3/run_summary.json` |

## Rejected / invalid experiments

| Experiment ID | Reason | Action |
|---------------|--------|--------|
| — | — | — |

## Notes

- The baseline is a local-root result. It is not a Drive/full-dataset score.
- The baseline has no git commit hash in its artifact record.
- The v2 joblib is not tracked in git.
- *Thalassia hemprichii* is held out; these are eight-class numbers.
- Phase 1 threshold-8 near-duplicate audit found 5 cross-split groups (10 items). D-003 remains open; absolute validation/test scores may be slightly optimistic until a group-aware split is approved. See `ml/artifacts/candidates/phase-01/near_duplicate_audit_thr8.json`.
- Test metrics in Phase 1 are authorized baseline reproduction evidence only (D-010); they cannot be used for selection.
- Phase 2 winner is the control; no imbalance treatment beat it by +0.005. `C1`/`C2`/`C3` fitted identical models at the frozen SVM; `C4`/`C5` lowered validation macro F1. D-008 remains open, but the no-improvement conclusion is threshold-independent.
- Phase 2 test split was not read: 245 test rows counted from the manifest, 0 test images loaded. Phase 2 run records use the phase-scoped D-012 schema and contain no test metrics.
- Phase 3 winner is `A2_current`; no augmentation alternative beat it by +0.005. Current augmentation is +0.070302 macro F1 vs no augmentation. `A6_targeted` reached 300 for two weak classes and was capped at 232/212 for the other two under the 3-copies-per-photo limit. Test split was not read: 245 rows counted, 0 loaded (D-012/D-013).
- Phase 4 winner is the `F0_v3_control` feature control; no candidate beat it by +0.005. Best alternative was `F7_morph_v4` at 0.464267 macro F1 (delta -0.010171). The control exactly reproduced Phase 3 `A2_current` metrics and model arrays. Test split was not read: 245 rows counted, 0 loaded (D-012/D-014). Phase 4 is APPROVED via D-015; run records remain `COMPLETE (pending review)` under the phase schema.
- Phase 5 winner is the `S0_control_rbf_C100_g0.01_none` SVM control; no candidate beat it by +0.005. Four configurations tied at 0.474437 macro F1 and the tie-break selected the control. Best distinct lower candidate was `RBF_C10_g0.01_none` at 0.474359 (delta -0.000078). Full 65-candidate grid: `ml/artifacts/candidates/phase-05/search_results.json`. Test split was not read: 245 rows counted, 0 loaded (D-012/D-015); all Phase 5 checks pass. Phase 5 is APPROVED via D-016; run records remain `COMPLETE (pending review)` under the phase schema.
- Phase 6 compared the four approved winners (`P2-C1_control_none`, `P3-A2_current`, `P4-F0_v3_control`, `P5-S0_control_rbf_C100_g0.01_none`) on the same validation split. All four are validation-equivalent controls: accuracy 0.538776, macro F1 0.474437, gap 0.525563. The tie-break selected `P5-S0_control_rbf_C100_g0.01_none`; the model, feature spec, label map, threshold, seed, and commit were frozen at SHA-256 `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4` (D-017). The official test was scored exactly once under D-018: 245 rows loaded/scored; raw accuracy 0.493878, raw macro F1 0.405690; accepted accuracy 0.600000 at 0.591837 coverage (145 accepted). The 85% line is UNMET for raw, accepted, and accepted-with-coverage>=30%. Feature parity passed on 245 validation rows (max abs diff 0.0) before test access; no post-test tuning occurred. Evidence: `reports/PHASE_6_SELECTION.md`; `ml/artifacts/candidates/phase-06/`; `ml/artifacts/candidates/phase-06/official_test/`.


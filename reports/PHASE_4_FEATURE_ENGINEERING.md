# Phase 4 — Feature Engineering

**Status:** APPROVED (orchestrator) — 19 Nov 2026; run records remain `COMPLETE (pending review)` under the phase schema.  
**Owner:** Agent 4  
**Decision:** D-014 (authorization), D-015 (approval)  
**Date:** 19 Nov 2026 (local; run timestamps UTC 2026-11-18)  
**Commit:** `4189a49a41b99ce345230cfa720020f7aa4654d8`

## Executive summary

- Control: `F0_v3_control` (Phase 3 `A2_current` augmentation, v3, 156 features).
- Control validation accuracy / macro F1: `0.538776` / `0.474437`.
- Winner: `F0_v3_control` — validation accuracy / macro F1: `0.538776` / `0.474437`.
- Best alternative delta vs control: `-0.010171`.
- Promotion: `False`; no improvement: `True`.
- No candidate reaches the +0.005 materiality threshold. Keep `F0_v3_control` as the Phase 5 feature control. Phase 4 approved via D-015.
- Test rows counted from the manifest: `245`; test rows loaded: `0`.
- All checks pass: `True`.

## Fixed contract

- SVM: RBF, `C=100`, `gamma=0.01`, `class_weight=None`, `probability=False`.
- Split: frozen Phase 1 manifest; train real `1142`, validation `245`, test `245` (counted only).
- Train augmentation: `A2_current` copied from Phase 3; `1667` total train rows in every condition.
- Feature contract: v2 `148`, v3 `156`; v4 appends 8 morphology features; masked v3 keeps `156`.
- Materiality: `+0.005` validation macro F1; `D-008 (OPEN, provisional)`.

## Conditions

| Condition | Family | Changed factor | Length | Val accuracy | Val macro F1 | Delta vs control | Fit s |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `F0_v3_control` | control | none (control: A2_current augmentation, v3 features) | 156 | 0.538776 | 0.474437 | +0.000000 | 0.247 |
| `F1_color_only` | ablation | color features only | 102 | 0.379592 | 0.362131 | -0.112307 | 0.228 |
| `F2_texture_only` | ablation | texture features only | 36 | 0.346939 | 0.242424 | -0.232013 | 0.271 |
| `F3_shape_only` | ablation | shape features only | 18 | 0.342857 | 0.312142 | -0.162295 | 0.166 |
| `F4_no_color` | ablation | color removed | 54 | 0.367347 | 0.282365 | -0.192073 | 0.266 |
| `F5_no_texture` | ablation | texture removed | 120 | 0.469388 | 0.427675 | -0.046762 | 0.211 |
| `F6_no_shape` | ablation | shape removed | 138 | 0.432653 | 0.386366 | -0.088072 | 0.286 |
| `F7_morph_v4` | morphology | eight morphology features appended | 164 | 0.530612 | 0.464267 | -0.010171 | 0.258 |
| `F8_masked_bg_v3` | segmentation | non-plant pixels masked before v3 extraction | 156 | 0.461224 | 0.432947 | -0.041490 | 0.283 |
| `F9_select64_v3` | selection | 64 of 156 v3 features selected | 64 | 0.448980 | 0.346070 | -0.128368 | 0.221 |
| `F10_pca32_v3` | reduction | 32 principal components of the v3 vector | 32 | 0.424490 | 0.352938 | -0.121499 | 0.189 |
| `F11_morph_select64_v4` | combined | v4 morphology plus 64 selected features | 64 | 0.428571 | 0.352410 | -0.122028 | 0.167 |

## Per-class validation F1

| Condition | `cymodocea_rotundata` | `cymodocea_serrulata` | `enhalus_acoroides` | `halodule_pinifolia` | `halodule_uninervis` | `halophila_minor` | `halophila_ovalis` | `syringodium_isoetifolium` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `F0_v3_control` | 0.2857 | 0.4615 | 0.7087 | 0.2353 | 0.4444 | 0.5000 | 0.5641 | 0.5957 |
| `F1_color_only` | 0.0727 | 0.4167 | 0.5070 | 0.4348 | 0.2619 | 0.3333 | 0.4000 | 0.4706 |
| `F2_texture_only` | 0.1579 | 0.1176 | 0.4662 | 0.1905 | 0.2368 | 0.0000 | 0.4593 | 0.3111 |
| `F3_shape_only` | 0.1667 | 0.1714 | 0.4037 | 0.2703 | 0.2529 | 0.4000 | 0.4918 | 0.3404 |
| `F4_no_color` | 0.2439 | 0.2000 | 0.4651 | 0.1667 | 0.2947 | 0.0000 | 0.4630 | 0.4255 |
| `F5_no_texture` | 0.1818 | 0.4167 | 0.5691 | 0.4762 | 0.4000 | 0.3333 | 0.5345 | 0.5098 |
| `F6_no_shape` | 0.1277 | 0.4000 | 0.5714 | 0.2353 | 0.3846 | 0.4000 | 0.4386 | 0.5333 |
| `F7_morph_v4` | 0.2941 | 0.4167 | 0.7087 | 0.2222 | 0.4202 | 0.5000 | 0.5690 | 0.5833 |
| `F8_masked_bg_v3` | 0.2564 | 0.3810 | 0.5426 | 0.4000 | 0.4035 | 0.5000 | 0.5217 | 0.4583 |
| `F9_select64_v3` | 0.2308 | 0.1481 | 0.5373 | 0.3529 | 0.4956 | 0.0000 | 0.4800 | 0.5238 |
| `F10_pca32_v3` | 0.1212 | 0.3333 | 0.5441 | 0.2105 | 0.3366 | 0.3333 | 0.5043 | 0.4400 |
| `F11_morph_select64_v4` | 0.2800 | 0.2667 | 0.5203 | 0.3333 | 0.4037 | 0.0000 | 0.4571 | 0.5581 |

## Feature specs

| Condition | Source | Transform | Model input | Selection | PCA variance |
| --- | --- | --- | ---: | --- | ---: |
| `F0_v3_control` | v3 | identity | 156 | — | — |
| `F1_color_only` | v3 | slice | 102 | — | — |
| `F2_texture_only` | v3 | slice | 36 | — | — |
| `F3_shape_only` | v3 | slice | 18 | — | — |
| `F4_no_color` | v3 | slice | 54 | — | — |
| `F5_no_texture` | v3 | slice | 120 | — | — |
| `F6_no_shape` | v3 | slice | 138 | — | — |
| `F7_morph_v4` | v4_morph | identity | 164 | — | — |
| `F8_masked_bg_v3` | v3_masked_bg | identity | 156 | — | — |
| `F9_select64_v3` | v3 | select | 64 | 64 features | — |
| `F10_pca32_v3` | v3 | pca | 32 | — | 0.8269 |
| `F11_morph_select64_v4` | v4_morph | select | 64 | 64 features | — |

## Control reproduction

- Reference: `D:\pepot\marinesee\ml\artifacts\candidates\phase-03\conditions\A2_current\model.joblib`.
- Reference accuracy / macro F1: `0.538776` / `0.474437`.
- Observed accuracy / macro F1: `0.538776` / `0.474437`.
- Metrics match: `{'accuracy': True, 'macro_f1': True}`.
- Model arrays match: `{'support_vectors': True, 'dual_coef': True, 'intercept': True, 'scaler_mean': True, 'scaler_scale': True}`.
- Predictions match: `True`.
- Reproduction pass: `True`.

## Verification

- Validation file hashes: `245` checked, mismatches `[]`.
- Feature parity: `36` comparisons, failures `[]`.
- Selector train-only probes: `3` applicable; all pass `True`; fit rows `[1667]`; validation rows used for fit `0`.
- Shared files unchanged: `True`; changed `[]`.
- Negative schema test: `True`.

| Check | Result |
| --- | --- |
| `manifest_hash_match` | PASS |
| `split_fingerprint_match` | PASS |
| `order_replay_membership_match` | PASS |
| `train_counts_match_manifest` | PASS |
| `val_counts_match_manifest` | PASS |
| `test_rows_counted_from_manifest` | PASS |
| `test_rows_loaded_zero` | PASS |
| `validation_hashes_match_manifest` | PASS |
| `no_test_key_in_phase3_cache` | PASS |
| `no_test_key_in_phase4_cache` | PASS |
| `no_test_metric_keys` | PASS |
| `same_svm_config` | PASS |
| `same_validation_labels` | PASS |
| `feature_specs_valid` | PASS |
| `condition_feature_lengths` | PASS |
| `feature_parity` | PASS |
| `selector_train_only` | PASS |
| `control_reproduction` | PASS |
| `v2_v3_unchanged` | PASS |
| `all_conditions_run` | PASS |
| `fixed_augmentation_control` | PASS |
| `schemas_valid` | PASS |
| `negative_schema_test` | PASS |
| `materiality_threshold_0.005` | PASS |
| `no_learned_representation` | PASS |
| `control_is_phase3_a2` | PASS |
| `all_pass` | PASS |

### Failures

- No check failed.

## Risks and limitations

- Test metrics are not computed; the test split stays locked (`D-012`, `D-014`).
- `D-008` is still OPEN: the +0.005 threshold is provisional and near-threshold deltas are not decisive.
- `D-003` near-duplicate leakage risk remains; `D-004` limits the dataset to local scope.
- Masked-background features use a border-median fill heuristic and can introduce edge artifacts.
- Morphology depends on the green-mask fallback; brown or pale blades can degrade those numbers.
- SelectKBest is supervised by train labels and can overfit minority classes.
- PCA is unsupervised and can mix color, texture, and shape information.
- Only handcrafted features are used; no learned or deep representation is introduced.

## Recommendation

Keep F0_v3_control for Phase 5: no candidate reaches the +0.005 validation macro-F1 threshold. Best alternative F7_morph_v4 delta -0.010171.

## Handoff

- Status: APPROVED (orchestrator) — 19 Nov 2026; run records remain `COMPLETE (pending review)` under the phase schema.
- Artifacts: `D:\pepot\marinesee\ml\artifacts\candidates\phase-04`.
- Checks: `D:\pepot\marinesee\ml\artifacts\candidates\phase-04\phase4_checks.json`.
- Report copy: `D:\pepot\marinesee\ml\artifacts\candidates\phase-04\phase4_report.md`.
- Re-run validation: `python -m ml.experiments.seagrass_ml.features.run_phase4 --run-all`.
- Regenerate report: `python -m ml.experiments.seagrass_ml.features.run_phase4 --report`.

## Open decisions

- `D-003` near-duplicate threshold.
- `D-008` materiality threshold.
- `D-009` technical stack.
- Any test access or shared-contract change requires a new decision.

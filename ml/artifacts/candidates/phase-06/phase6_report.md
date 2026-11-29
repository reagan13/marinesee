# Phase 6 — Evaluation and Selection

**Status:** APPROVED — 19 Nov 2026 (D-019); official test scored once  
**Owner:** Agent 6  
**Decision:** D-016 (Phase 6 validation authorization); D-017 (selection); D-018 (official test); D-019 (approval)  
**Created:** 2026-11-18T21:24:21Z  
**Selected:** `P5-S0_control_rbf_C100_g0.01_none`  
**Freeze SHA-256:** `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4`  
**Test access:** `COMPLETE` — D-018; runs completed `1`  

## Summary

- Approved candidates compared: `4`.
- Selected candidate: `P5-S0_control_rbf_C100_g0.01_none`; validation macro F1 `0.474437`, accuracy `0.538776`.
- Train/validation gap: `0.525563`.
- Validation-frozen threshold: `0.44`; accepted accuracy `65.49%` at coverage `57.96%`.
- Selection used validation only.
- The selected configuration was frozen and hashed before test access.
- Official test raw accuracy `0.493878`, raw macro F1 `0.405690`.
- Official test accepted accuracy `60.00%` at coverage `59.18%`.
- 85% line: raw `UNMET`; accepted `UNMET`; accepted with coverage >=30% `UNMET`.

## Candidate comparison

| Rank | Candidate | Phase | Changed factors | Val macro F1 | Val accuracy | Gap | Probability | Flags |
|---:|---|---|---:|---:|---:|---:|---|---|
| 1 | `P5-S0_control_rbf_C100_g0.01_none` | phase-05-svm-optimization | 0 | 0.474437 | 0.538776 | 0.525563 | True | 0 |
| 2 | `P4-F0_v3_control` | phase-04-feature-engineering | 0 | 0.474437 | 0.538776 | 0.525563 | False | 0 |
| 3 | `P3-A2_current` | phase-03-augmentation | 0 | 0.474437 | 0.538776 | 0.525563 | False | 0 |
| 4 | `P2-C1_control_none` | phase-02-imbalance | 0 | 0.474437 | 0.538776 | 0.525563 | False | 0 |

All four approved winners are the same validation-equivalent control. Their validation predictions and metrics are identical; the ranking therefore follows the documented tie-break.

## Selection

- Rule: `validation_macro_f1`; tie-break: validation accuracy, then fewer changed factors, then probability-enabled artifact for thresholding, then later declared phase order.
- Selected: `P5-S0_control_rbf_C100_g0.01_none`.
- Justification: All four approved winners are validation-equivalent controls. The documented tie-break prefers the configuration with no changed factors, a probability-enabled artifact for the validation-frozen threshold, and the later approved phase order.
- Rejected alternatives: `P4-F0_v3_control`, `P3-A2_current`, `P2-C1_control_none` — validation-equivalent controls.

## Deltas vs control

| Candidate | Δ macro F1 | Δ accuracy | Material (+0.005) |
|---|---:|---:|---|
| `P2-C1_control_none` | +0.000000 | +0.000000 | False |
| `P3-A2_current` | +0.000000 | +0.000000 | False |
| `P4-F0_v3_control` | +0.000000 | +0.000000 | False |
| `P5-S0_control_rbf_C100_g0.01_none` | +0.000000 | +0.000000 | False |

The +0.005 materiality line is provisional (D-008 OPEN). No candidate improved.

## Selected per-class validation

| Class | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| `cymodocea_rotundata` | 23 | 0.416667 | 0.217391 | 0.285714 |
| `cymodocea_serrulata` | 13 | 0.461538 | 0.461538 | 0.461538 |
| `enhalus_acoroides` | 60 | 0.671642 | 0.750000 | 0.708661 |
| `halodule_pinifolia` | 11 | 0.333333 | 0.181818 | 0.235294 |
| `halodule_uninervis` | 52 | 0.400000 | 0.500000 | 0.444444 |
| `halophila_minor` | 3 | 1.000000 | 0.333333 | 0.500000 |
| `halophila_ovalis` | 60 | 0.578947 | 0.550000 | 0.564103 |
| `syringodium_isoetifolium` | 23 | 0.583333 | 0.608696 | 0.595745 |

## Selected confusion matrix

Rows are true classes; columns are predicted classes.

| True \ Pred | C. rotundata | C. serrulata | E. acoroides | Hd. pinifolia | Hd. uninervis | Hp. minor | Hp. ovalis | S. isoetifolium |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C. rotundata | 5 | 2 | 4 | 0 | 7 | 0 | 5 | 0 |
| C. serrulata | 0 | 6 | 2 | 0 | 3 | 0 | 2 | 0 |
| E. acoroides | 2 | 2 | 45 | 0 | 7 | 0 | 3 | 1 |
| Hd. pinifolia | 0 | 0 | 0 | 2 | 4 | 0 | 4 | 1 |
| Hd. uninervis | 1 | 2 | 6 | 3 | 26 | 0 | 8 | 6 |
| Hp. minor | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 |
| Hp. ovalis | 2 | 0 | 9 | 0 | 14 | 0 | 33 | 2 |
| S. isoetifolium | 2 | 1 | 1 | 1 | 3 | 0 | 1 | 14 |

## Error slices and confidence

| Item | Value |
|---|---|
| Validation errors | 113 |
| Mean confidence (correct) | 0.541026 |
| Mean confidence (wrong) | 0.442667 |
| Accepted errors at threshold | 49 |

Top selected confusions:

| True | Predicted | Count |
|---|---|---:|
| `halophila_ovalis` | `halodule_uninervis` | 14 |
| `halophila_ovalis` | `enhalus_acoroides` | 9 |
| `halodule_uninervis` | `halophila_ovalis` | 8 |
| `cymodocea_rotundata` | `halodule_uninervis` | 7 |
| `enhalus_acoroides` | `halodule_uninervis` | 7 |

## Runtime and stability

| Candidate | Recorded wall seconds | Validation inference ms |
|---|---:|---:|
| `P2-C1_control_none` | 1.0 | 36.054 |
| `P3-A2_current` | 1.0 | 30.904 |
| `P4-F0_v3_control` | 0.0 | 29.684 |
| `P5-S0_control_rbf_C100_g0.01_none` | 0.0 | 32.007 |

- Stability check declared: `False`. No multi-seed or repeated-run stability check was declared in advance.
- Model predictions are deterministic for a fixed artifact and validation matrix.
- Recorded wall time is coarse (whole seconds); inference time is local wall time.

## Frozen configuration

- Freeze SHA-256: `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4`.
- Commit: `4189a49a41b99ce345230cfa720020f7aa4654d8`.
- Manifest SHA-256: `6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8`.
- Split fingerprint: `54502bc7fa7bac17ad75086fa685477cab1cd1489d36946451ea473f741127cf`.
- Feature contract: `v3`, length `156`; augmentation `A2_current`.
- SVM: `{'C': 100.0, 'class_weight': None, 'gamma': 0.01, 'kernel': 'rbf', 'probability': True}`.
- Model artifact: `D:\pepot\marinesee\ml\artifacts\candidates\phase-06\frozen\model.joblib` (`a38aa57811f16484aa0dafb7bb7dae75e83a4236196b7a13e1c033d58ab58f7c`).
- Feature spec: `D:\pepot\marinesee\ml\artifacts\candidates\phase-06\frozen\feature_spec.json`.
- Label map: `D:\pepot\marinesee\ml\artifacts\candidates\phase-06\frozen\label_map.json`.
- Threshold: `D:\pepot\marinesee\ml\artifacts\candidates\phase-06\frozen\threshold.json`.

## Official test results

| Metric | Raw | Accepted at threshold |
|---|---:|---:|
| Accuracy | 0.493878 | 0.600000 |
| Macro F1 | 0.405690 | n/a |
| Coverage | 1.000000 | 0.591837 |
| Accepted photos | 245 | 145 |

- 85% raw accuracy: `UNMET`.
- 85% accepted accuracy: `UNMET` at coverage `59.18%`.
- 85% accepted with coverage >=30%: `UNMET`.
- Raw and accepted results are reported separately; accepted photos are not a substitute for raw accuracy.

### Official test per-class

| Class | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| `cymodocea_rotundata` | 22 | 0.363636 | 0.363636 | 0.363636 |
| `cymodocea_serrulata` | 13 | 0.545455 | 0.461538 | 0.500000 |
| `enhalus_acoroides` | 60 | 0.636364 | 0.583333 | 0.608696 |
| `halodule_pinifolia` | 11 | 0.416667 | 0.454545 | 0.434783 |
| `halodule_uninervis` | 52 | 0.441176 | 0.576923 | 0.500000 |
| `halophila_minor` | 4 | 0.000000 | 0.000000 | 0.000000 |
| `halophila_ovalis` | 60 | 0.526316 | 0.500000 | 0.512821 |
| `syringodium_isoetifolium` | 23 | 0.350000 | 0.304348 | 0.325581 |

### Official test confusion matrix

| True \ Pred | C. rotundata | C. serrulata | E. acoroides | Hd. pinifolia | Hd. uninervis | Hp. minor | Hp. ovalis | S. isoetifolium |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C. rotundata | 8 | 0 | 0 | 0 | 6 | 0 | 5 | 3 |
| C. serrulata | 2 | 6 | 1 | 0 | 0 | 0 | 3 | 1 |
| E. acoroides | 3 | 0 | 35 | 1 | 9 | 0 | 10 | 2 |
| Hd. pinifolia | 0 | 0 | 2 | 5 | 3 | 0 | 1 | 0 |
| Hd. uninervis | 3 | 1 | 5 | 2 | 30 | 0 | 6 | 5 |
| Hp. minor | 1 | 0 | 1 | 0 | 1 | 0 | 1 | 0 |
| Hp. ovalis | 2 | 1 | 8 | 3 | 14 | 0 | 30 | 2 |
| S. isoetifolium | 3 | 3 | 3 | 1 | 5 | 0 | 1 | 7 |

- Test access record: `2026-11-18T21:37:16Z`; freeze `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4`; one run.
- Feature parity on 245 validation rows: `True`; max abs diff `0.0`.

## Acceptance criteria status

| ID | Status | Evidence |
|---|---|---|
| AC-P6-01 | MET | Same validation manifest, fingerprint, feature contract, and 245 validation rows. |
| AC-P6-02 | MET | Per-class metrics and confusion matrix in this report and `comparison.json`. |
| AC-P6-03 | MET | Selection used validation only; the official test followed under D-018. |
| AC-P6-04 | MET | Official test scored once on the frozen test split. |
| AC-P6-05 | MET | Raw and accepted-photo metrics are reported separately in the official test section. |
| AC-P6-06 | MET | Stated explicitly: raw UNMET, accepted UNMET. |
| AC-P6-07 | MET | Configuration was frozen and hashed before test access; no post-test tuning occurred. |

## Test access

- Status: `COMPLETE`.
- Completed at: `2026-11-18T21:37:16Z` by Agent 6 (authorized by human project owner via D-018).
- Test rows counted / loaded / scored: `245` / `245` / `245`.
- Official test access is complete; no further test run is allowed.

## Limitations

- All approved winners are the same control; the comparison does not establish a model improvement.
- D-008 materiality remains provisional; D-003 near-duplicate leakage risk remains open.
- Local dataset only (D-004); eight trainable classes; *Thalassia hemprichii* is held out.
- Small validation supports (`halophila_minor` n=3, `halodule_pinifolia` n=11) limit claims.
- The accepted-photo threshold was fitted on validation only; accepted test metrics apply it without refitting.

## Handoff to Phase 7

- Use only the frozen artifact referenced by the freeze hash; test access is complete under D-018.
- Do not change the model, feature spec, label map, threshold, split, or SVM configuration after test access.
- Official test results are recorded; raw and accepted results remain separate.
- Phase 7 remains NOT_STARTED until Phase 6 is approved.


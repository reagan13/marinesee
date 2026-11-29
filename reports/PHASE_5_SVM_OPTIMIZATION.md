# Phase 5 — SVM Optimization

**Status:** APPROVED — 19 Nov 2026 (D-016); run records remain COMPLETE (pending review)  
**Owner:** Agent 5  
**Decision:** D-015 (Phase 5 authorization); D-016 (Phase 5 approval)  
**Date:** 19 Nov 2026 (local; run timestamps UTC 2026-11-18)  
**Commit:** `4189a49a41b99ce345230cfa720020f7aa4654d8`  
**Feature contract:** `v3`, length `156`, augmentation `A2_current`  
**Control:** `S0_control_rbf_C100_g0.01_none`  
**Winner:** `S0_control_rbf_C100_g0.01_none`  
**Conclusion:** no improvement; retain `S0_control_rbf_C100_g0.01_none`  
**All checks pass:** `True`

## Summary

- Declared search: `65` candidates from the RBF grid, linear grid, and class-weight interactions.
- Control validation macro F1: `0.474437`; accuracy `0.538776`.
- Winner validation macro F1: `0.474437`; accuracy `0.538776`.
- Delta vs control: macro F1 `0.000000`; accuracy `0.000000`.
- Materiality threshold: `0.005` (D-008 (OPEN, provisional)); material: `False`; promote: `False`.
- Train/validation gap delta: `0.000000`; stability guard `0.05`; stability OK: `True`.
- Test access: `False`; rows counted `245`; rows loaded `0`.

## Declared search space

| Item | Declaration |
|---|---|
| Control | RBF `C=100`, `gamma=0.01`, `class_weight=None`; v3; A2_current |
| RBF grid | C `[0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0]`; gamma `['scale', 0.001, 0.003, 0.01, 0.03, 0.1]`; `class_weight=None` |
| Linear grid | C `[0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0]`; `class_weight=None` |
| Class weights | balanced RBF C `[10.0, 100.0]`, gamma `['scale', 0.01, 0.03]`; balanced linear C `[0.01, 0.1, 1.0]` |
| Selection | validation macro F1; tie-break validation accuracy, then smaller C, then declared grid order |
| Refit | search `probability=False`; winner `probability=True`; threshold on validation only |
| Test | locked; no test metrics in records |

## Full validation results

Sorted by validation macro F1. The full machine-readable grid is in `search_results.json`.

| Candidate | Family | Kernel | C | gamma | class_weight | Val macro F1 | Val acc | Gap | Δ vs control |
|---|---|---|---:|---:|---|---:|---:|---:|---:|
| `S0_control_rbf_C100_g0.01_none` | control | rbf | 100.0 | 0.01 | None | 0.474437 | 0.538776 | 0.525563 | 0.000000 |
| `RBF_C100_g0.01_balanced` | class_weight_interaction | rbf | 100.0 | 0.01 | balanced | 0.474437 | 0.538776 | 0.525563 | 0.000000 |
| `RBF_C300_g0.01_none` | rbf_grid | rbf | 300.0 | 0.01 | None | 0.474437 | 0.538776 | 0.525563 | 0.000000 |
| `RBF_C1000_g0.01_none` | rbf_grid | rbf | 1000.0 | 0.01 | None | 0.474437 | 0.538776 | 0.525563 | 0.000000 |
| `RBF_C10_g0.01_none` | rbf_grid | rbf | 10.0 | 0.01 | None | 0.474359 | 0.526531 | 0.524109 | -0.000078 |
| `RBF_C10_g0.01_balanced` | class_weight_interaction | rbf | 10.0 | 0.01 | balanced | 0.473157 | 0.522449 | 0.521882 | -0.001281 |
| `RBF_C30_g0.01_none` | rbf_grid | rbf | 30.0 | 0.01 | None | 0.471956 | 0.534694 | 0.528044 | -0.002482 |
| `RBF_C30_gscale_none` | rbf_grid | rbf | 30.0 | scale | None | 0.455333 | 0.514286 | 0.543616 | -0.019104 |
| `RBF_C30_g0.003_none` | rbf_grid | rbf | 30.0 | 0.003 | None | 0.446418 | 0.514286 | 0.532620 | -0.028020 |
| `RBF_C3_gscale_none` | rbf_grid | rbf | 3.0 | scale | None | 0.439106 | 0.510204 | 0.494498 | -0.035331 |
| `RBF_C100_gscale_none` | rbf_grid | rbf | 100.0 | scale | None | 0.432164 | 0.506122 | 0.567836 | -0.042273 |
| `RBF_C100_gscale_balanced` | class_weight_interaction | rbf | 100.0 | scale | balanced | 0.432164 | 0.506122 | 0.567836 | -0.042273 |
| `RBF_C300_gscale_none` | rbf_grid | rbf | 300.0 | scale | None | 0.432164 | 0.506122 | 0.567836 | -0.042273 |
| `RBF_C1000_gscale_none` | rbf_grid | rbf | 1000.0 | scale | None | 0.432164 | 0.506122 | 0.567836 | -0.042273 |
| `RBF_C1_g0.01_none` | rbf_grid | rbf | 1.0 | 0.01 | None | 0.431537 | 0.477551 | 0.443396 | -0.042900 |
| `RBF_C300_g0.003_none` | rbf_grid | rbf | 300.0 | 0.003 | None | 0.431507 | 0.485714 | 0.568493 | -0.042931 |
| `RBF_C1000_g0.003_none` | rbf_grid | rbf | 1000.0 | 0.003 | None | 0.431507 | 0.485714 | 0.568493 | -0.042931 |
| `RBF_C3_g0.01_none` | rbf_grid | rbf | 3.0 | 0.01 | None | 0.428240 | 0.485714 | 0.538927 | -0.046197 |
| `RBF_C100_g0.003_none` | rbf_grid | rbf | 100.0 | 0.003 | None | 0.424236 | 0.473469 | 0.574713 | -0.050202 |
| `RBF_C10_gscale_none` | rbf_grid | rbf | 10.0 | scale | None | 0.423459 | 0.493878 | 0.564048 | -0.050978 |
| `RBF_C10_gscale_balanced` | class_weight_interaction | rbf | 10.0 | scale | balanced | 0.422488 | 0.489796 | 0.563194 | -0.051950 |
| `RBF_C1_gscale_none` | rbf_grid | rbf | 1.0 | scale | None | 0.405618 | 0.461224 | 0.396564 | -0.068819 |
| `RBF_C10_g0.003_none` | rbf_grid | rbf | 10.0 | 0.003 | None | 0.401615 | 0.473469 | 0.517904 | -0.072823 |
| `RBF_C10_g0.03_none` | rbf_grid | rbf | 10.0 | 0.03 | None | 0.378665 | 0.502041 | 0.621335 | -0.095772 |
| `RBF_C10_g0.03_balanced` | class_weight_interaction | rbf | 10.0 | 0.03 | balanced | 0.378665 | 0.502041 | 0.621335 | -0.095772 |
| `RBF_C30_g0.03_none` | rbf_grid | rbf | 30.0 | 0.03 | None | 0.378665 | 0.502041 | 0.621335 | -0.095772 |
| `RBF_C100_g0.03_none` | rbf_grid | rbf | 100.0 | 0.03 | None | 0.378665 | 0.502041 | 0.621335 | -0.095772 |
| `RBF_C100_g0.03_balanced` | class_weight_interaction | rbf | 100.0 | 0.03 | balanced | 0.378665 | 0.502041 | 0.621335 | -0.095772 |
| `RBF_C300_g0.03_none` | rbf_grid | rbf | 300.0 | 0.03 | None | 0.378665 | 0.502041 | 0.621335 | -0.095772 |
| `RBF_C1000_g0.03_none` | rbf_grid | rbf | 1000.0 | 0.03 | None | 0.378665 | 0.502041 | 0.621335 | -0.095772 |
| `RBF_C3_g0.03_none` | rbf_grid | rbf | 3.0 | 0.03 | None | 0.378075 | 0.502041 | 0.621445 | -0.096363 |
| `RBF_C3_g0.003_none` | rbf_grid | rbf | 3.0 | 0.003 | None | 0.370709 | 0.444898 | 0.418184 | -0.103728 |
| `RBF_C1000_g0.001_none` | rbf_grid | rbf | 1000.0 | 0.001 | None | 0.353788 | 0.440816 | 0.645731 | -0.120649 |
| `RBF_C300_g0.001_none` | rbf_grid | rbf | 300.0 | 0.001 | None | 0.353279 | 0.457143 | 0.632700 | -0.121159 |
| `RBF_C100_g0.001_none` | rbf_grid | rbf | 100.0 | 0.001 | None | 0.349522 | 0.457143 | 0.586601 | -0.124915 |
| `RBF_C1_g0.03_none` | rbf_grid | rbf | 1.0 | 0.03 | None | 0.348384 | 0.477551 | 0.636517 | -0.126053 |
| `LIN_C0.01_balanced` | class_weight_interaction | linear | 0.01 | — | balanced | 0.343525 | 0.416327 | 0.216468 | -0.130913 |
| `LIN_C0.1_balanced` | class_weight_interaction | linear | 0.1 | — | balanced | 0.330362 | 0.412245 | 0.388838 | -0.144075 |
| `RBF_C30_g0.001_none` | rbf_grid | rbf | 30.0 | 0.001 | None | 0.329456 | 0.440816 | 0.520980 | -0.144981 |
| `LIN_C0.03_none` | linear_grid | linear | 0.03 | — | None | 0.323035 | 0.420408 | 0.324106 | -0.151402 |
| `RBF_C10_g0.001_none` | rbf_grid | rbf | 10.0 | 0.001 | None | 0.320623 | 0.420408 | 0.406907 | -0.153814 |
| `LIN_C0.01_none` | linear_grid | linear | 0.01 | — | None | 0.315649 | 0.408163 | 0.242418 | -0.158789 |
| `LIN_C0.3_none` | linear_grid | linear | 0.3 | — | None | 0.312129 | 0.420408 | 0.462214 | -0.162309 |
| `LIN_C0.1_none` | linear_grid | linear | 0.1 | — | None | 0.307668 | 0.412245 | 0.410270 | -0.166770 |
| `RBF_C0.3_g0.01_none` | rbf_grid | rbf | 0.3 | 0.01 | None | 0.289010 | 0.412245 | 0.311985 | -0.185428 |
| `LIN_C1_balanced` | class_weight_interaction | linear | 1.0 | — | balanced | 0.288841 | 0.379592 | 0.526321 | -0.185596 |
| `RBF_C3_g0.001_none` | rbf_grid | rbf | 3.0 | 0.001 | None | 0.283598 | 0.379592 | 0.295854 | -0.190840 |
| `LIN_C0.003_none` | linear_grid | linear | 0.003 | — | None | 0.280147 | 0.387755 | 0.144894 | -0.194290 |
| `LIN_C1_none` | linear_grid | linear | 1.0 | — | None | 0.278708 | 0.367347 | 0.544762 | -0.195729 |
| `RBF_C0.3_gscale_none` | rbf_grid | rbf | 0.3 | scale | None | 0.275810 | 0.404082 | 0.246369 | -0.198627 |
| `RBF_C1_g0.003_none` | rbf_grid | rbf | 1.0 | 0.003 | None | 0.271917 | 0.379592 | 0.365577 | -0.202521 |
| `LIN_C0.001_none` | linear_grid | linear | 0.001 | — | None | 0.253452 | 0.367347 | 0.101560 | -0.220986 |
| `LIN_C3_none` | linear_grid | linear | 3.0 | — | None | 0.251957 | 0.342857 | 0.607099 | -0.222480 |
| `RBF_C1_g0.001_none` | rbf_grid | rbf | 1.0 | 0.001 | None | 0.250588 | 0.371429 | 0.155845 | -0.223849 |
| `RBF_C0.3_g0.003_none` | rbf_grid | rbf | 0.3 | 0.003 | None | 0.250091 | 0.375510 | 0.156175 | -0.224347 |
| `RBF_C0.3_g0.001_none` | rbf_grid | rbf | 0.3 | 0.001 | None | 0.216941 | 0.367347 | 0.084880 | -0.257497 |
| `RBF_C3_g0.1_none` | rbf_grid | rbf | 3.0 | 0.1 | None | 0.181875 | 0.346939 | 0.818125 | -0.292563 |
| `RBF_C10_g0.1_none` | rbf_grid | rbf | 10.0 | 0.1 | None | 0.181875 | 0.346939 | 0.818125 | -0.292563 |
| `RBF_C30_g0.1_none` | rbf_grid | rbf | 30.0 | 0.1 | None | 0.181875 | 0.346939 | 0.818125 | -0.292563 |
| `RBF_C100_g0.1_none` | rbf_grid | rbf | 100.0 | 0.1 | None | 0.181875 | 0.346939 | 0.818125 | -0.292563 |
| `RBF_C300_g0.1_none` | rbf_grid | rbf | 300.0 | 0.1 | None | 0.181875 | 0.346939 | 0.818125 | -0.292563 |
| `RBF_C1000_g0.1_none` | rbf_grid | rbf | 1000.0 | 0.1 | None | 0.181875 | 0.346939 | 0.818125 | -0.292563 |
| `RBF_C0.3_g0.03_none` | rbf_grid | rbf | 0.3 | 0.03 | None | 0.157833 | 0.318367 | 0.382619 | -0.316605 |
| `RBF_C1_g0.1_none` | rbf_grid | rbf | 1.0 | 0.1 | None | 0.155936 | 0.330612 | 0.844064 | -0.318502 |
| `RBF_C0.3_g0.1_none` | rbf_grid | rbf | 0.3 | 0.1 | None | 0.089955 | 0.281633 | 0.212050 | -0.384483 |

## Factor comparisons

| Comparison | Best candidate | Val macro F1 | Val acc | Gap |
|---|---|---:|---:|---:|
| Best RBF | `S0_control_rbf_C100_g0.01_none` | 0.474437 | 0.538776 | 0.525563 |
| Best linear | `LIN_C0.01_balanced` | 0.343525 | 0.416327 | 0.216468 |
| Best balanced | `RBF_C100_g0.01_balanced` | 0.474437 | 0.538776 | 0.525563 |

## Winner refit

- Winner search metrics: macro F1 `0.474437`, accuracy `0.538776`, gap `0.525563`.
- Probability refit validation metrics: macro F1 `0.474437`, accuracy `0.538776`.
- `predict_proba` available: `True`.
- Frozen retake threshold: `0.44`; rule: `best accepted accuracy with coverage >= 0.50`.
- Accepted validation accuracy: `0.654930`; coverage: `0.579592`.
- Accepted validation accuracy meets the 85% study line: `False`.
- Winner artifact: `winner/model.joblib` with `feature_spec.json`, `label_map.json`, `metrics.json`, `threshold.json`.

## Per-class validation (winner)

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| `halodule_pinifolia` | 0.333333 | 0.181818 | 0.235294 | 11 |
| `cymodocea_rotundata` | 0.416667 | 0.217391 | 0.285714 | 23 |
| `halodule_uninervis` | 0.400000 | 0.500000 | 0.444444 | 52 |
| `cymodocea_serrulata` | 0.461538 | 0.461538 | 0.461538 | 13 |
| `halophila_minor` | 1.000000 | 0.333333 | 0.500000 | 3 |
| `halophila_ovalis` | 0.578947 | 0.550000 | 0.564103 | 60 |
| `syringodium_isoetifolium` | 0.583333 | 0.608696 | 0.595745 | 23 |
| `enhalus_acoroides` | 0.671642 | 0.750000 | 0.708661 | 60 |

## Checks

- Manifest hash match: `True`.
- Split fingerprint match: `True`.
- Control reproduction: `True`.
- Determinism: `True`.
- Schemas valid: `True`; negative test rejected: `True`.
- Test lock: `True`; test rows counted/loaded `245`/`0`.
- Shared `ml/src` unchanged: `True`.
- Failed checks: `[]`.

## Decision

- Winner: `S0_control_rbf_C100_g0.01_none`; parameters `rbf`, `C=100.0`, `gamma=0.01`, `class_weight=None`.
- Materially better than control: `False`; stability OK: `True`; promote: `False`; no improvement: `True`.
- A higher validation score with a larger train/validation gap is not automatically better; the gap and stability guard are reported.

## Limitations and open decisions

- Validation-only experiment; the test split is locked (D-012/D-015).
- +0.005 materiality remains provisional (D-008 OPEN).
- Local-only dataset (D-004) and eight trainable classes; *Thalassia hemprichii* is held out.
- D-003 near-duplicate risk remains open; scores may be slightly optimistic.
- Probability calibration can change confidence behavior; the threshold is frozen on validation only.
- sklearn 1.9 warns that `SVC(probability=True)` is deprecated for removal in 1.11; Phase 5 follows the approved contract, so revisit calibration before Phase 7.

## Handoff

- Status: `APPROVED` via D-016; run records remain `COMPLETE (pending review)` per schema.
- Artifacts: `D:\pepot\marinesee\ml\artifacts\candidates\phase-05`.
- Report: `D:\pepot\marinesee\reports\PHASE_5_SVM_OPTIMIZATION.md`.
- Shared `ml/src` changes requested: none.
- Open decisions: D-008 materiality remains provisional; D-003 near-duplicate risk remains open.
- Phase 6 is authorized for validation-only evaluation; do not score the test split without a new written authorization.

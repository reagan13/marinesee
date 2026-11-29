# Final Report — Seagrass SVM Improvement

**Status:** REVIEW_REQUIRED — Phase 7 packaging complete  
**Artifact:** `ml/artifacts/v3/`  
**Source freeze:** `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4`  
**Official test:** scored once on 18 Nov 2026; not rerun

## 1. Summary

- Final configuration: `P5-S0_control_rbf_C100_g0.01_none`
- Feature version and length: `v3`, `156`
- Data root: `D:\pepot\marinesee\assets\species\Seagrass`
- Validation macro F1: `0.4744`
- Test accuracy / macro F1: `0.4939` / `0.4057`
- 85% study line: `UNMET`
- Artifact and commit: `ml/artifacts/v3/svm_seagrass_v3.joblib`; model SHA-256
  `a38aa57811f16484aa0dafb7bb7dae75e83a4236196b7a13e1c033d58ab58f7c`;
  source commit `4189a49a41b99ce345230cfa720020f7aa4654d8`

The v3 artifact is a byte-for-byte copy of the frozen Phase 6 model. No
retuning, threshold change, split change, augmentation change, or second
official test run occurred.

## 2. Baseline

| Item | Value |
|------|-------|
| Baseline run | `20261106T172238348Z-svm` |
| SVM | RBF, `C=100`, `gamma=0.01`, balanced |
| Feature | v3, 156 |
| Validation accuracy / macro F1 | 0.5388 / 0.4744 |
| Test accuracy / macro F1 | 0.4939 / 0.4059 |
| 85% met? | No |

## 3. Data and split

- Study species: nine.
- Trainable classes: eight.
- Held out: *Thalassia hemprichii*.
- Data root: `D:\pepot\marinesee\assets\species\Seagrass`
- Counts: train real `1,142`; augmented train `1,667`; validation `245`; test
  `245`; augmented copies `525`.
- Manifest SHA-256:
  `6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8`
- Split fingerprint:
  `54502bc7fa7bac17ad75086fa685477cab1cd1489d36946451ea473f741127cf`
- Seed: `42`.
- Known leakage limitations: near-duplicate risk (`D-003`); local-root subset
  (`D-004`); small per-class support.

## 4. Selected configuration

| Item | Value |
|------|-------|
| Selection basis | Validation only |
| Classifier | SVM |
| Kernel | RBF |
| C / gamma | `100.0` / `0.01` |
| Class weight | `None` |
| Feature version | `v3` (156) |
| Augmentation | `A2_current` |
| Imbalance treatment | None |
| Threshold | `0.44`, fitted on validation only |
| Probability | `True` |

## 5. Validation results

| Metric | Value |
|--------|-------|
| Accuracy | 0.5388 |
| Macro F1 | 0.4744 |
| Weighted F1 | 0.5300 |
| Accepted accuracy | 0.6549 |
| Coverage | 0.5796 |
| Accepted photos | 142 / 245 |
| Train/validation gap, macro F1 | 0.5256 |

Per-class validation:

| Class | Precision | Recall | F1 | Support |
|-------|----------:|-------:|---:|--------:|
| `cymodocea_rotundata` | 0.4167 | 0.2174 | 0.2857 | 23 |
| `cymodocea_serrulata` | 0.4615 | 0.4615 | 0.4615 | 13 |
| `enhalus_acoroides` | 0.6716 | 0.7500 | 0.7087 | 60 |
| `halodule_pinifolia` | 0.3333 | 0.1818 | 0.2353 | 11 |
| `halodule_uninervis` | 0.4000 | 0.5000 | 0.4444 | 52 |
| `halophila_minor` | 1.0000 | 0.3333 | 0.5000 | 3 |
| `halophila_ovalis` | 0.5789 | 0.5500 | 0.5641 | 60 |
| `syringodium_isoetifolium` | 0.5833 | 0.6087 | 0.5957 | 23 |

## 6. Official test results

| Metric | Value |
|--------|-------|
| Accuracy | 0.4939 |
| Macro F1 | 0.4057 |
| Weighted F1 | 0.4900 |
| Accepted accuracy | 0.6000 |
| Coverage | 0.5918 |
| Accepted photos | 145 / 245 |
| 85% raw status | UNMET |
| 85% accepted status | UNMET |
| 85% accepted-coverage status | MET (coverage >= 0.30) |

Per-class test:

| Class | Precision | Recall | F1 | Support |
|-------|----------:|-------:|---:|--------:|
| `cymodocea_rotundata` | 0.3636 | 0.3636 | 0.3636 | 22 |
| `cymodocea_serrulata` | 0.5455 | 0.4615 | 0.5000 | 13 |
| `enhalus_acoroides` | 0.6364 | 0.5833 | 0.6087 | 60 |
| `halodule_pinifolia` | 0.4167 | 0.4545 | 0.4348 | 11 |
| `halodule_uninervis` | 0.4412 | 0.5769 | 0.5000 | 52 |
| `halophila_minor` | 0.0000 | 0.0000 | 0.0000 | 4 |
| `halophila_ovalis` | 0.5263 | 0.5000 | 0.5128 | 60 |
| `syringodium_isoetifolium` | 0.3500 | 0.3043 | 0.3256 | 23 |

Confusion matrix, rows = true and columns = predicted in label-map order:

```text
[[ 8  0  0  0  6  0  5  3]
 [ 2  6  1  0  0  0  3  1]
 [ 3  0 35  1  9  0 10  2]
 [ 0  0  2  5  3  0  1  0]
 [ 3  1  5  2 30  0  6  5]
 [ 1  0  1  0  1  0  1  0]
 [ 2  1  8  3 14  0 30  2]
 [ 3  3  3  1  5  0  1  7]]
```

## 7. Comparison to baseline

| Metric | Baseline | Final | Delta |
|--------|---------:|------:|------:|
| Validation macro F1 | 0.4744 | 0.4744 | 0.0000 |
| Validation accuracy | 0.5388 | 0.5388 | 0.0000 |
| Test accuracy | 0.4939 | 0.4939 | 0.0000 |
| Test macro F1 | 0.4059 | 0.4057 | -0.0002 |
| Train/test gap, macro F1 | ~0.506 | 0.5943 | ~+0.088 |

The small negative delta is within rounding of the recorded baseline; no
material improvement was found.

## 8. What helped / what did not

- Imbalance: no material validation gain; kept `class_weight=None`.
- Augmentation: `A2_current` retained as the approved control.
- Features: `F0_v3_control` retained. `F7_morph_v4` was worse by `-0.010171`
  validation macro F1.
- SVM configuration: Phase 5 search found no material improvement.
- Null or negative results: all Phase 5 alternatives failed the provisional
  materiality threshold (`D-008`); Phase 6 candidates tied.
- Official test: raw `49.39%`; accepted-photo `60.00%` at `59.18%` coverage.

## 9. Artifact and inference validation

- Artifact path: `ml/artifacts/v3/svm_seagrass_v3.joblib`
- Provenance path: `ml/artifacts/v3/provenance.json`
- Label map: `ml/artifacts/v3/label_map.json`, eight classes, hash
  `2277c0c1b917f6277b438be3606a2e1d5d74680de990e446385541768a256216`
- Feature spec: `ml/artifacts/v3/feature_spec.json`, v3 length 156, hash
  `d9eacbf0a73058119891ad1113bfa271aa6f6cc2ef7950cc9da50bfa5fccaaee`
- Model load without dataset: PASS in a clean process; `n_features_in_=156`
- Health endpoint: PASS; reports `svm_v2` because v2 remains the default
- Identify contract: PASS; `slug`, `confidence`, `low_confidence`, and `top`
  keys unchanged
- App change required: No
- Baseline artifacts unchanged: PASS; v1/v2 hashes unchanged

Phase 7 checks: `27/27` PASS; see `ml/artifacts/v3/checks.json` and
`reports/PHASE_7_INTEGRATION.md`.

## 10. Limitations

- Eight trainable classes; ninth held out.
- Local-root subset differs from the full Drive dataset.
- Near-duplicate risk is unresolved (`D-003`).
- Small per-class support, especially `halophila_minor`.
- Threshold and coverage trade-off: accepted accuracy is 60%, not 85%.
- Materiality threshold remains provisional (`D-008`).
- Reproducibility depends on the recorded environment and frozen manifest.

## 11. Decisions referenced

See `ml/specs/seagrass-ml-improvement/reports/DECISIONS.md`:

`D-001` through `D-020`. Key decisions: `D-012` test lock, `D-016` Phase 6
authorization, `D-017` freeze selection, `D-018` one official test run,
`D-019` Phase 6 approval and Phase 7 authorization, and `D-020` v3 packaging
with v2 kept as default.

## 12. Reproduction

```text
commit: 4189a49a41b99ce345230cfa720020f7aa4654d8 (frozen model; packaging working tree)
environment: Python 3.12.10; numpy 2.5.4; scikit-learn 1.9.1; scikit-image 0.26.0; scipy 1.18.1; joblib 1.6.0
command(s): .venv\Scripts\python.exe -m ml.experiments.seagrass_ml.evaluation.run_official --report
            .venv\Scripts\python.exe -m ml.experiments.seagrass_ml.integration.run_phase7
data root: D:\pepot\marinesee\assets\species\Seagrass
manifest hash: 6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8
seed: 42
artifact hash: a38aa57811f16484aa0dafb7bb7dae75e83a4236196b7a13e1c033d58ab58f7c
```

Do not run `run_official --run` again. The official test was accessed once.

## 13. Claim statement

The 85% study line is `UNMET` for raw held-out test accuracy and `UNMET` for
the accepted-photo claim. No other accuracy claim is made.

## 14. Approval

| Role | Name | Date | Status |
|------|------|------|--------|
| Agent 7 | | 19 Nov 2026 | Submitted |
| Agent 6 | | | |
| Orchestrator | | | |
| Human owner | | | |


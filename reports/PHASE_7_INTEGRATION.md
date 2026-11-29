# Phase 7 — Integration and Final Validation

**Status:** REVIEW_REQUIRED  
**Owner:** Agent 7  
**Artifact:** `ml\artifacts\v3`  
**Source freeze:** `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4`  
**Official test:** scored once; not rerun  
**Default model:** `v2` (unchanged; D-020)

## 1. Summary

- Final configuration: `P5-S0_control_rbf_C100_g0.01_none`
- Feature: `v3` length `156`
- Validation accuracy / macro F1: `0.5388` / `0.4744`
- Test accuracy / macro F1: `0.4939` / `0.4057`
- Accepted test accuracy / coverage: `0.6000` / `59.18%`
- 85% line: `UNMET` (raw and accepted-photo claims)
- v3 artifact SHA-256: `a38aa57811f16484aa0dafb7bb7dae75e83a4236196b7a13e1c033d58ab58f7c`

The frozen Phase 6 artifact was copied byte-for-byte. No retuning,
threshold change, split change, or second test run occurred.

## 2. Artifact

| File | SHA-256 | Bytes |
|------|---------|------:|
| `feature_spec.json` | `d9eacbf0a73058119891ad1113bfa271aa6f6cc2ef7950cc9da50bfa5fccaaee` | 2302 |
| `label_map.json` | `2277c0c1b917f6277b438be3606a2e1d5d74680de990e446385541768a256216` | 247 |
| `metrics.json` | `a20547490073827e14d05f48934c2d1630279c6c22d898d8518ad0a6fa38a32e` | 4187 |
| `provenance.json` | `c196ac32cca67fb5c25cc57ca7dacf6af8ed5c2b4c4ebbdb6a5e90d6f7174475` | 2575 |
| `svm_seagrass_v3.joblib` | `a38aa57811f16484aa0dafb7bb7dae75e83a4236196b7a13e1c033d58ab58f7c` | 2090601 |
| `threshold.json` | `89fc8257dcc0d25cfedb537f440f3aea013a0abcca0dda8f1b44b54f1059d766` | 283 |

Provenance: `ml\artifacts\v3/provenance.json`  
Metrics: `ml\artifacts\v3/metrics.json`  
Checks: `ml\artifacts\v3/checks.json`

## 3. Inference validation

| Check | Result | Detail |
|-------|--------|--------|
| artifact_files_present | PASS | ['artifact_manifest.json', 'checks.json', 'feature_spec.json', 'label_map.json', 'metrics.json', 'provenance.json', 'run_summary.json', 'svm_seagrass_v3.joblib', 'threshold.json'] |
| artifact_manifest_hashes | PASS | {'feature_spec.json': {'bytes': 2302, 'sha256': 'd9eacbf0a73058119891ad1113bfa271aa6f6cc2ef7950cc9da50bfa5fccaaee'}, 'label_map.json': {'bytes': 247, 'sha256': '2277c0c1b917f6277b438be3606a2e1d5d74680de990e446385541768a256216'}, 'metrics.json': {'bytes': 4187, 'sha256': 'a20547490073827e14d05f48934c2d1630279c6c22d898d8518ad0a6fa38a32e'}, 'provenance.json': {'bytes': 2575, 'sha256': 'c196ac32cca67fb5c25cc57ca7dacf6af8ed5c2b4c4ebbdb6a5e90d6f7174475'}, 'svm_seagrass_v3.joblib': {'bytes': 2090601, 'sha256': 'a38aa57811f16484aa0dafb7bb7dae75e83a4236196b7a13e1c033d58ab58f7c'}, 'threshold.json': {'bytes': 283, 'sha256': '89fc8257dcc0d25cfedb537f440f3aea013a0abcca0dda8f1b44b54f1059d766'}} |
| source_freeze_matches | PASS | 461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4 |
| model_bytes_exact | PASS | a38aa57811f16484aa0dafb7bb7dae75e83a4236196b7a13e1c033d58ab58f7c |
| feature_spec_exact | PASS | v3 |
| label_map_exact | PASS | {'0': 'cymodocea_rotundata', '1': 'cymodocea_serrulata', '2': 'enhalus_acoroides', '3': 'halodule_pinifolia', '4': 'halodule_uninervis', '5': 'halophila_minor', '6': 'halophila_ovalis', '7': 'syringodium_isoetifolium'} |
| feature_length | PASS | 156 |
| clean_process_load | PASS | 156 |
| classes_match | PASS | ['cymodocea_rotundata', 'cymodocea_serrulata', 'enhalus_acoroides', 'halodule_pinifolia', 'halodule_uninervis', 'halophila_minor', 'halophila_ovalis', 'syringodium_isoetifolium'] |
| feature_vector_length | PASS | (156,) |
| model_input_length | PASS | 156 |
| probability_sum | PASS | 0.9999999999999998 |
| api_identify_status | PASS | 200 |
| api_success_keys | PASS | ['data', 'success'] |
| api_data_keys | PASS | ['confidence', 'low_confidence', 'slug', 'top'] |
| api_slug | PASS | cymodocea_rotundata |
| api_confidence | PASS | 0.4202083369375733 |
| api_low_confidence | PASS | True |
| api_top3 | PASS | [{'slug': 'cymodocea_rotundata', 'p': 0.4202083369375733}, {'slug': 'halophila_ovalis', 'p': 0.22024996062766744}, {'slug': 'enhalus_acoroides', 'p': 0.1299540039806548}] |
| api_threshold | PASS | 0.44 |
| health_default_v2 | PASS | svm_v2 |
| error_empty | PASS | empty body |
| error_oversize | PASS | oversize body |
| error_unreadable | PASS | invalid image |
| app_parser_contract | PASS | api_classifier.dart |
| baseline_artifacts_unchanged | PASS | v1/v2 hashes |
| official_test_not_rerun | PASS | 1 |

The health endpoint still reports `svm_v2` because `v2` remains the
runtime default. The v3 contract check injects the v3 model into the
existing handler; the API shape and Flutter parser are unchanged.

## 4. Official test results

| Metric | Value |
|--------|------:|
| Raw accuracy | 0.493878 |
| Raw macro F1 | 0.405690 |
| Raw weighted F1 | 0.490049 |
| Accepted accuracy | 0.600000 |
| Accepted coverage | 0.591837 |
| Accepted photos | 145 / 245 |
| Retake threshold | 0.44 |
| 85% raw | UNMET |
| 85% accepted | UNMET |

### Per-class test results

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

## 5. What helped / what did not

- Imbalance: no material validation gain; kept `class_weight=None`.
- Augmentation: `A2_current` retained as the approved control.
- Features: `F0_v3_control` retained; `F7_morph_v4` was worse by `-0.010171`.
- SVM: Phase 5 search found no material improvement.
- Official test: raw `49.39%`, accepted-photo `60.00%` at `59.18%` coverage.

## 6. Decisions

- `D-016` Phase 6 validation authorization.
- `D-017` frozen configuration selection.
- `D-018` one official test run.
- `D-019` Phase 6 approval and Phase 7 authorization.
- `D-020` v3 packaging with `v2` kept as default.

## 7. Limitations

- Eight trainable classes; *Thalassia hemprichii* is held out.
- Local dataset subset; Drive full dataset remains the study source.
- Near-duplicate risk is unresolved (`D-003`).
- Small per-class support; threshold/coverage trade-off.
- Materiality threshold remains provisional (`D-008`).

## 8. Handoff

Reproduce packaging and checks:

```bat
cd D:\pepot\marinesee
.venv\Scripts\python.exe -m ml.experiments.seagrass_ml.integration.run_phase7
```

Do not use `--run` on the official test runner again.

## 9. Approval

| Role | Name | Date | Status |
|------|------|------|--------|
| Agent 7 | | 19 Nov 2026 | Submitted |
| Agent 6 | | | |
| Orchestrator | | | |
| Human owner | | | |

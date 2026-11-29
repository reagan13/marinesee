# Controlled 156-feature v3 extractor comparison

One fit on the frozen V2 originals-only training set; no crops, augmentation, test photos, or full grid.

## Extractor provenance

Exact historical v3 code from `docs/22-project-status-report.md` was reproduced from `ml/src` at frozen commit `4189a49a41b99ce345230cfa720020f7aa4654d8`.

| Source | Git blob |
| --- | --- |
| `ml/src/preprocess.py` | `5105cd4d6772e23ecb89b39b46e50e3f4841ee7a` |
| `ml/src/leaf_focus.py` | `c2fcd36b31fd2ff8c5870fca7b504edc8f94dea5` |
| `ml/src/features.py` | `e410d857a16616b128c1fc63b964b970eed39fa4` |

`feature_spec('v3')` length: 156.
Input: plant crop, then 256px RGB; image size 256.
Spec: v2 plant-mask blobs and blade width, plus max width, base width, tip width, taper, endpoint count, circularity, and axis lengths.

## Dataset verification

- Training originals: 2,035; validation originals: 382.
- Validation key SHA-256: `38c41a18004745aa03b9e3c32fecd904ca315d560d5a39a4756df530c7362d0a`; matches saved grid 17 result.
- Observation groups: 1,193 training, 258 validation; zero overlap.
- Phase 3 hold: `assets/species/Seagrass/Enhalus acoroides dataset (all)/inaturalist/297273950_1_inat.jpg`; absent from training.
- Saved grid 17 predictions were recomputed against validation labels and matched accuracy, macro F1, and every per-species recall.

## Validation results

Grid index 17: {'kernel': 'rbf', 'C': 1, 'gamma': 0.001, 'class_weight': 'balanced'}.

| Extractor | Accuracy | Macro F1 |
| --- | ---: | ---: |
| V2 grid 17 (saved 448-feature result) | 0.3586 | 0.2375 |
| Historical v3 (156 features, fresh fit) | 0.3115 | 0.2360 |

## Per-species validation recall

| Species | Support | V2 grid 17 recall | v3 recall | Delta |
| --- | ---: | ---: | ---: | ---: |
| Cymodocea rotundata | 25 | 0.1200 | 0.1200 | +0.0000 |
| Cymodocea serrulata | 9 | 0.0000 | 0.2222 | +0.2222 |
| Enhalus acoroides | 91 | 0.2967 | 0.3516 | +0.0549 |
| Halodule pinifolia | 21 | 0.2857 | 0.5238 | +0.2381 |
| Halodule uninervis | 53 | 0.2264 | 0.1887 | -0.0377 |
| Halophila minor | 3 | 0.0000 | 0.0000 | +0.0000 |
| Halophila ovalis | 72 | 0.5000 | 0.2917 | -0.2083 |
| Syringodium isoetifolium | 20 | 0.2500 | 0.1500 | -0.1000 |
| Thalassia hemprichii | 88 | 0.5455 | 0.4205 | -0.1250 |

Winner by macro F1, then accuracy tie-breaker: **v2_grid17_448**.

## Artifacts

- Pipeline: `version-2/data/processed/v3-extractor-comparison/pipeline.joblib`
- Config and metrics: `version-2/data/processed/v3-extractor-comparison/comparison.json`
- v3 feature cache: `version-2/data/processed/v3-extractor-comparison/v3-features.npz` (reused: False)
- Extractor workers: 8; extraction seconds: 290.0.
- Existing `crop-features.jsonl`, Phase 4 candidates, checkpoints, and the 471 reserved test photos were not changed.
- No full grid search and no test evaluation were run.

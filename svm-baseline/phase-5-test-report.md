# MarineSee Version 2 Phase 5 final test

Created: 2026-11-22T14:45:40.494818+00:00

## Model selection and Phase 4 stop

Active Phase 4 trainer was stopped. Completed fits: **62/64**.
The 64-fit grid was stopped early; missing fits: [['originals_plus_crops', 6], ['originals_plus_crops', 7]].
Selected `originals` grid 17: {'kernel': 'rbf', 'C': 1, 'gamma': 0.001, 'class_weight': 'balanced'} by validation macro F1, validation accuracy, originals-only, recorded grid order.
Validation accuracy 0.3586; validation macro F1 0.2375.

## Export verification

Reloaded export reproduced **382/382** saved validation predictions with 0 mismatches.
Pipeline SHA-256: `5dd46a1747167e576aa1743d175838238337f684acf79e80074cc21fb786553c`.
Extractor SHA-256: `6ffabd80f15f4a312e74fd2f85aea54ead56d712d1f5b9f9dc9842eda5efb0e1`.
Training versions: `{'python': '3.12.10', 'scikit-learn': '1.9.0', 'numpy': '2.5.3', 'scipy': '1.18.1', 'joblib': '1.6.0', 'threadpoolctl': '3.6.0'}`; scoring versions: `{'python': '3.12.10', 'scikit-learn': '1.9.1', 'numpy': '2.5.4', 'scipy': '1.18.1', 'joblib': '1.6.0', 'threadpoolctl': '3.7.0'}`.

## Test split and scoring

Test photos: 471; keys SHA-256 `0db375c09413532cb1692b251cd6b50f865f4e954a71515c5c2e03822aa55810`.
Groups: 1193 training, 258 validation, 258 test; zero overlap.
Phase 3 hold remains in training: `assets/species/Seagrass/Enhalus acoroides dataset (all)/inaturalist/297273950_1_inat.jpg`.
Test feature file SHA-256: `aa80d91a2efd7ee7cade2f14c8fb2785c8b9c30b6e81b91547f626cf6c5cdc99`; extracted with the exported 448-feature extractor.
Scoring mode: fresh single pipeline.predict call.

## Final test results

Correct: **172/471**.
Test accuracy: **0.3652** (36.52%).
Test macro F1: **0.2344**.
Study 85% accuracy target: **NOT MET**.

## Per-species test metrics

| Species | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| Cymodocea rotundata | 0.1905 | 0.1081 | 0.1379 | 37 |
| Cymodocea serrulata | 0.1538 | 0.0833 | 0.1081 | 24 |
| Enhalus acoroides | 0.5306 | 0.4906 | 0.5098 | 106 |
| Halodule pinifolia | 0.0556 | 0.0909 | 0.0690 | 11 |
| Halodule uninervis | 0.2419 | 0.2542 | 0.2479 | 59 |
| Halophila minor | 0.0000 | 0.0000 | 0.0000 | 4 |
| Halophila ovalis | 0.4151 | 0.4731 | 0.4422 | 93 |
| Syringodium isoetifolium | 0.1351 | 0.2381 | 0.1724 | 21 |
| Thalassia hemprichii | 0.4224 | 0.4224 | 0.4224 | 116 |

## Confusion matrix

Rows are true species; columns are predicted species.

| True / Predicted | Cymodocea rotundata | Cymodocea serrulata | Enhalus acoroides | Halodule pinifolia | Halodule uninervis | Halophila minor | Halophila ovalis | Syringodium isoetifolium | Thalassia hemprichii |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cymodocea rotundata | 4 | 0 | 8 | 0 | 3 | 0 | 11 | 6 | 5 |
| Cymodocea serrulata | 1 | 2 | 4 | 1 | 7 | 0 | 4 | 1 | 4 |
| Enhalus acoroides | 3 | 3 | 52 | 1 | 14 | 0 | 14 | 7 | 12 |
| Halodule pinifolia | 0 | 0 | 2 | 1 | 1 | 0 | 0 | 2 | 5 |
| Halodule uninervis | 7 | 2 | 9 | 1 | 15 | 0 | 9 | 5 | 11 |
| Halophila minor | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| Halophila ovalis | 0 | 2 | 6 | 4 | 10 | 0 | 44 | 3 | 24 |
| Syringodium isoetifolium | 0 | 0 | 3 | 3 | 3 | 0 | 2 | 5 | 5 |
| Thalassia hemprichii | 4 | 4 | 14 | 7 | 9 | 0 | 21 | 8 | 49 |

## Reproducibility record

- Export: `version-2/data/processed/phase-5/winner/export.json` (SHA-256 `b04cb314eb28684737f604e84126c6bc67dd215f92247e15c1ced330ae9b4385`).
- Pipeline: `version-2/data/processed/phase-5/winner/pipeline.joblib`.
- Exported extractor: `version-2/data/processed/phase-5/winner/extractor/ImageFeatures.cs`.
- Split SHA-256: `5a092f9dbcb201c1b5deb95b5771620c7f28d8a0e1b9c64e8068cf86856f1a12`; hold SHA-256: `95c2b454bbfbe37d2d8912eb15e60772333f7e6bba0bbae9895ea8f4d1363236`.
- Phase 3 features SHA-256: `2a08cf34c6d6b2954e2c8863a11ac980417120aeca936f6dbd7a61ea0d171ae9`.
- Per-photo predictions: `version-2/data/processed/phase-5/test-predictions.json`.
- Metrics JSON: `version-2/data/processed/phase-5/test-metrics.json`.
- No retraining, tuning, preprocessing changes, alternate candidates, or test-based model changes were performed.

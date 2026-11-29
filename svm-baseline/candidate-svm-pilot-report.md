# MarineSee V2 readiness-candidate SVM pilot

**Decision: HOLD.** This is a separate proposal-only pilot. The existing Phase 4 run, dataset, checkpoints, and 471 reserved test photos are unchanged. No full grid was run.

## Candidate dataset

Source: `version-2/data/readiness/proposed-dataset-manifest.json` applied to `version-2/data/processed/phase-3/crop-features.jsonl`.
- Training originals: 2,029
- Retained training crops: 9,765
- Full validation photos: 382
- Applied correction: original `362276411` / photo `661213811` and its eight derived crops relabeled from *Enhalus acoroides* to *Thalassia hemprichii* in the candidate only.
- Held: six disputed training photos and their 40 derived crops are excluded from the candidate. The existing `297273950` training hold remains intact.
- Candidate feature SHA-256: `eaee0bab8e36d2310b3a22171fd3f7d9d6628a0a1be624146f89713c6e9cfba7`
- Validation keys SHA-256: `38c41a18004745aa03b9e3c32fecd904ca315d560d5a39a4756df530c7362d0a` (identical to the existing Phase 4 run).

## Augmentation provenance

Verified 36 photometric variants from 9 eligible *Halophila minor* training originals in 5 observation groups. Each source has four variants (brightness and contrast at 0.9 and 1.1); all source and output hashes match the local manifest. Groups stay in train and introduce no new observations.
- Augmentation manifest SHA-256: `febe2b7c4ac94c6ea3197b563ba34979ce52be985cef112ec1203b2d4cd99fa6`
- Augmentation feature SHA-256: `706b73e32b27878a386f61702e08016b9b22d63e94c0b26151185b6d32e16d98`
- Extractor parity: 4 frozen-extractor spot-checks; maximum absolute difference 5.55e-17.

## Matched fits

Exactly two SVM fits used grid index 17: `kernel=rbf`, `C=1`, `gamma=0.001`, `class_weight=balanced`. Both fits used the same 382 full validation photos and the same frozen 448-dimension feature extractor.

| Fit | Training rows | Accuracy | Validation macro F1 | *H. minor* correct |
|---|---:|---:|---:|---:|
| Candidate as-is | 11,794 | 0.2984 | 0.2133 | 0/3 |
| Candidate + 36 augmentations | 11,830 | 0.2984 | 0.2132 | 0/3 |

*H. minor* support is 3 full validation photos from 2 observation groups.

## Per-species validation recall

| Species | Support | Candidate recall | + augmentations recall | Delta |
|---|---:|---:|---:|---:|
| Cymodocea rotundata | 25 | 0.2400 | 0.2400 | +0.0000 |
| Cymodocea serrulata | 9 | 0.0000 | 0.0000 | +0.0000 |
| Enhalus acoroides | 91 | 0.2967 | 0.2967 | +0.0000 |
| Halodule pinifolia | 21 | 0.2857 | 0.2857 | +0.0000 |
| Halodule uninervis | 53 | 0.1887 | 0.1887 | +0.0000 |
| Halophila minor | 3 | 0.0000 | 0.0000 | +0.0000 |
| Halophila ovalis | 72 | 0.4861 | 0.4861 | +0.0000 |
| Syringodium isoetifolium | 20 | 0.2000 | 0.2000 | +0.0000 |
| Thalassia hemprichii | 88 | 0.2955 | 0.2955 | +0.0000 |

*H. minor* prediction detail (candidate as-is / candidate plus augmentations):

| Validation photo | As-is prediction | + augmentations prediction |
|---|---|---|
| `assets/species/Seagrass/Halophila minor dataset (all)/inaturalist/152599382_1_inat.jpg` | Cymodocea rotundata (wrong) | Cymodocea rotundata (wrong) |
| `assets/species/Seagrass/Halophila minor dataset (all)/inaturalist/152599382_2_inat.jpg` | Thalassia hemprichii (wrong) | Halophila ovalis (wrong) |
| `assets/species/Seagrass/Halophila minor dataset (all)/inaturalist/258933002_1_inat.jpeg` | Halophila ovalis (wrong) | Halophila ovalis (wrong) |

## Interpretation

The augmentations are photometric variants of the same nine source originals, not independent observations. Compare only these two matched fits; do not treat either as a final model or as test-set evidence. The 85% target remains unmeasured on the reserved test set, and the overall readiness recommendation remains HOLD.

## Artifacts

- `version-2/data/processed/candidate-svm-pilot/candidate-features.jsonl`
- `version-2/data/processed/candidate-svm-pilot/augmentation-features.jsonl`
- `version-2/data/processed/candidate-svm-pilot/comparison.json`
- `version-2/data/processed/candidate-svm-pilot/candidate.joblib` and `version-2/data/processed/candidate-svm-pilot/candidate_plus_augmentations.joblib`
- `version-2/data/processed/candidate-svm-pilot/candidate-manifest.json`
- `version-2/data/processed/candidate-svm-pilot/augmentation-extraction.json`
- This report: `version-2/candidate-svm-pilot-report.md`

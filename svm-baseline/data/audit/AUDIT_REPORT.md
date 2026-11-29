# MarineSee Version 2 dataset and preprocessing audit

Status: audit complete; no labels, crops, split, features, checkpoints, or Phase 4 job were modified. Test photos were reserved and not used except for split exclusion checks. The label audit normalizes one verified synonym for comparison only; working labels and the nine locked study names are unchanged.

## Scope and automatic checks

- Source lookup:
  - 1,729 unique iNaturalist observations cached and checked.
  - All cache entries are `ok` after HTTP 429 repair; no actual missing source records remain.
- Labels:
  - 2,918 manifest label rows checked.
  - 2,889 split photos covered.
  - 87 species-rank source names were normalized for audit comparison only: `Oceana serrulata` to the locked study label `Cymodocea serrulata`. Both the raw and normalized names are retained in `labels/source-name-normalizations.json` and `.csv`.
  - Source-label flags and model-prediction disagreements were kept in separate columns/files.
- Images and crops:
  - 2,418 originals checked: 2,035 eligible train, 1 training hold, 382 validation.
  - 9,805 approved crops checked from 1,951 source photos.
  - 471 test photos were not scanned or used for pilots.
- Validation:
  - 382 grid 17 full-photo validation predictions checked.
  - 47 observation groups have multiple validation photos; 24 changed outcome and are included as paired views.
- Perceptual hashes:
  - 0 near-duplicate pairs at existing `dhash <= 4`.
  - 0 near-duplicate pairs at ImageHash `phash <= 8`.
  - 0 cross-label pairs; 0 train-validation pairs.
- Total file-level checks: 15,523 (2,918 label rows + 2,418 originals + 9,805 crops + 382 validation predictions), plus 1,729 unique source-record lookups.

## Taxonomy normalization (audit comparison only)

Kew Plants of the World Online accepts *Oceana serrulata* and lists *Cymodocea serrulata* as a homotypic synonym ([Kew POWO `Oceana serrulata`](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:77183513-1); inverse [Kew POWO `Cymodocea serrulata`](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:602938-1) record). The audit therefore compares the verified source name `Oceana serrulata` as the locked study label `Cymodocea serrulata` before deciding whether a label disagrees. This is scoped to the audit: the raw source name is preserved alongside `normalized_source_taxon_name` for all 87 affected photos, `source-label-flags.json` no longer counts them as conflicts, and no working label, image folder, split, feature file, or checkpoint was changed. See `human-decision-shortlist.md` for the remaining human decisions.

## Main problems

1. Source taxonomy conflicts
   - Before normalization: 95 photos had a source species outside the locked 9-species list and 96 photos had `source_label_disagreement`.
   - After normalization: 8 photos have a source species outside the locked list and 9 photos have `source_label_disagreement`.
   - 87 synonym-only `Cymodocea serrulata -> Oceana serrulata` flags are cleared; raw and normalized names remain traceable in `labels/source-name-normalizations.json` and `.csv`.
   - `Halophila ovalis -> Halophila major`: 8 photos, kept for human review.
   - One staged correction: `Enhalus acoroides -> Thalassia hemprichii`, observation `362276411`, photo `661213811`, status `staged_not_applied`.

2. Source record quality
   - 27 photos have order/family/state-of-matter source IDs; 18 also have identification conflicts.
   - 25 photos have below-species source IDs, mostly `Halophila ovalis ovalis`.
   - 1 photo has `exact_photo_match_uncertain`: `277690202_2_inat.jpeg`, observation `277690202`, photo `498611740`.

3. Model and framing
   - Grid 17 original-only validation is 137/382 correct and 245/382 incorrect.
   - Model disagreement is not treated as source-label disagreement.
   - Cleanlab/OOF review flagged the top 100 training photos, but OOF accuracy was only 0.3361, so these are review flags only.

4. Image/crop quality flags
   - Originals: `likely_blur=228`, `small_foreground=246`, `background_heavy=245`, `low_plant_density=248`, `whole_frame_proposal_fallback=2`.
   - Crops: `crop_off_proposal=981`, `background_heavy_crop=981`, `low_plant_coverage_crop=981`, `near_full_frame_crop=491`, `very_small_crop=491`.
   - These are review flags from training-only percentile thresholds, not automatic rejection.

## Human decisions

See `human-decision-shortlist.md`. The local gallery is `gallery/index.html` with 366 cases; its first nine cases are the remaining source-label conflicts, and the 87 cleared synonym rows are not review decisions.

## SVM pilots

Both pilots used the same baseline SVM settings as grid 17: `rbf`, `C=1`, `gamma=0.001`, `class_weight="balanced"`, and the same 382-photo validation set. Test photos were not used.

### Pilot 1: deterministic OpenCV plant-region preprocessing

- Three training-only rules were compared with grouped 3-fold CV:
  - `largest_component`: accuracy 0.3440, macro F1 0.2131.
  - `proposal_top`: accuracy 0.3243, macro F1 0.1890.
  - `plant_union`: accuracy 0.3337, macro F1 0.1960.
- Selected rule: `largest_component`, with full-frame fallback.
- Validation result:
  - Full-frame control with the same Python feature path: accuracy 0.3691, macro F1 0.2479.
  - Selected plant-region rule: accuracy 0.3560, macro F1 0.2299.
  - Fallback rate: 15.23% train, 18.85% validation.
- Recommendation: do not change preprocessing. The rule was worse overall; a few species improved, but rare species remained at 0 recall.

### Pilot 2: observation-group balancing with existing crops

- Training set: 2,035 originals plus 9,805 approved crops; 1,193 distinct observation groups.
- Saved grid 17 baselines:
  - Originals only: accuracy 0.3586, macro F1 0.2375.
  - Originals plus crops, unweighted: accuracy 0.3037, macro F1 0.2166.
- Group-balanced variants:
  - Full inverse-group weighting: accuracy 0.2461, macro F1 0.1748.
  - Half-strength inverse-group weighting: accuracy 0.2696, macro F1 0.1932.
- Recommendation: do not change weighting. It improved `Cymodocea rotundata` and `Enhalus acoroides` recall but sharply reduced `Thalassia hemprichii`, `Halodule uninervis`, and overall score.

## Decision

Keep the current original-only grid 17 setup for the next Phase 4 comparison. Neither pilot is supported by the measured validation result.

## Outputs

- `labels/source-label-flags.json`, `labels/source-label-flags.csv`
- `labels/source-name-normalizations.json`, `labels/source-name-normalizations.csv`
- `labels/proposed-label-corrections.json`, `labels/proposed-label-corrections.csv`
- `labels/label-audit.json`
- `labels/model-label-flags.json`, `labels/model-label-flags.csv`, `labels/model-label-flags-all.json`
- `images/original-metrics.csv`, `images/crop-metrics.csv`, `images/thresholds.json`
- `images/validation-flag-comparison.json`, `images/paired-views.json`, `images/near-duplicates.json`, `images/near-duplicates.csv`
- `images/image-audit-summary.json`
- `pilots/plant-region-pilot.json`, `pilots/plant-region-decisions.csv`, `pilots/plant-region-features.npz`, `pilots/plant-region-boxes.json`
- `pilots/group-balance-pilot.json`
- `gallery/index.html`, `gallery/gallery-cases.json`
- `human-decision-shortlist.md`

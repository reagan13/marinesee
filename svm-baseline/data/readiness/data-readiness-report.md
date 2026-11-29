# MarineSee Version 2 data-readiness report

## Decision: HOLD for one small SVM comparison

The candidate set is not ready. The *Halophila minor* coverage gap is unresolved: 9 training originals from 5 independent observation groups remain, with no eligible additions in the existing collection. Eight *Halophila ovalis* source disagreements remain unresolved, and the proposed relabel/hold changes have not been approved or applied. Do not retrain, recrop, or change preprocessing.

This report and [proposed-dataset-manifest.json](proposed-dataset-manifest.json) are proposal records only. Existing manifests, crops, features, checkpoints, the running Phase 4 job, and the 471 reserved test photos are unchanged.

## 1. Source-label decisions

Audit normalization of *Oceana serrulata* to the locked label *Cymodocea serrulata* was already handled and is not reopened here. The nine remaining disagreements were reviewed by observation using the exact source photo, cached taxon, full identification history, quality grade, exact-photo match, and local V2/historical notes.

| Observation / photo | Split | Source taxon | Current ID tally | Decision | Action in proposal |
|---|---|---|---|---|---|
| `171771630` / `298103372` | validation | *Halophila major* | 2 major, 0 ovalis | hold_for_unresolved_identity | Keep in validation baseline, flagged; no evaluation-set change |
| `178343336` / `310320207` | train | *Halophila major* | 2 major, 1 ovalis | hold_for_unresolved_identity | Exclude original and 5 crops |
| `178343336` / `310320222` | train | *Halophila major* | 2 major, 1 ovalis | hold_for_unresolved_identity | Exclude original and 3 crops |
| `334466477` / `607397073` | validation | *Halophila major* | 1 major, 1 Alismatales | hold_for_unresolved_identity | Keep in validation baseline, flagged; no evaluation-set change |
| `4384157` / `5260485` | train | *Halophila major* | 3 major, 1 ovalis (maverick) | hold_for_unresolved_identity | Exclude original and 8 crops |
| `4776354` / `5817261` | train | *Halophila major* | 4 major, 0 ovalis | hold_for_unresolved_identity | Exclude original and 8 crops |
| `4776354` / `5817262` | train | *Halophila major* | 4 major, 0 ovalis | hold_for_unresolved_identity | Exclude original and 8 crops |
| `80321418` / `131639138` | train | *Halophila major* | 1 major | hold_for_unresolved_identity | Exclude original and 8 crops |
| `362276411` / `661213811` | train | *Thalassia hemprichii* | 2 Thalassia, 0 Enhalus | verified_correction | Proposed relabel of original and 8 crops to *Thalassia hemprichii* |

No case met the `keep_with_evidence` bar: no local record supplies a cited taxonomy update, specialist determination, or visual review supporting the *H. ovalis* folder label. The *H. major* records are source-reported outside the locked nine; if a future cited review verifies any of them, propose exclusion from the candidate dataset, not a tenth class. Full identification histories, exact photo URLs, and per-photo reasons are in the proposed manifest under `source_label_decisions`.

The Enhalus case is different: the staged correction cites the cached record for observation `362276411` / photo `661213811`, where `exact_photo_match` and `photo_url_id_match` are true, the current taxon is research-grade *Thalassia hemprichii*, and both current IDs are Thalassia while the observer's earlier *Enhalus acoroides* ID is non-current. The Phase 3 specimen-display hold note belongs to observation `297273950` (photo `535350683`), remains an existing training hold, and is not evidence for this correction. *Thalassia hemprichii* is one of the nine locked species. The correction is recorded in the proposal only and is not applied to existing files.

## 2. Crop carry-through and validation separation

Seven disputed training photos supplied 48 approved crops. The proposal carries each decision to every derived crop:

| Source observation / photo | Crops | Proposed crop action |
|---|---:|---|
| `178343336` / `310320207` | 5 | held with original |
| `178343336` / `310320222` | 3 | held with original |
| `4384157` / `5260485` | 8 | held with original |
| `4776354` / `5817261` | 8 | held with original |
| `4776354` / `5817262` | 8 | held with original |
| `80321418` / `131639138` | 8 | held with original |
| `362276411` / `661213811` | 8 | relabeled to *Thalassia hemprichii* with original |

Totals: 40 crops held with six unresolved originals; 8 crops carry the verified correction. No other crop was changed.

The two disputed validation photos (`298103372`, `607397073`) have no approved crops. They remain in the 382-photo validation baseline with their original working labels and are annotated as unresolved in the proposal. No validation label was changed, no validation photo was removed, and any future exclusion would require a separate approved split revision.

## 3. Coverage review

### Halophila minor

Baseline: 9 training originals from 5 independent observation groups (`138296021`, `205270628`, `218805683`, `390248441`, `98965319`). Proposed additions: **none**.

Checked 16 locally available files from 9 observations that are new to V2 under `data/raw/nine-species-minor/`, plus the cached iNaturalist records. They collapse to 4 capture groups: April Guam night (`352268427`), September Guam pair (`399637455`, `399637459`), Shenzhen (`403895023`), and November Guam session (`414938885`, `414938892`, `414938909`, `414938914`, `414938915`). All are new to V2 by path, observation, photo, and SHA-256; nearest V2 dHash distances are 15-21 and pHash distances 94-104, so none is an exact or near duplicate. They are still ineligible: conflicting ID history, soft focus or habitat framing, weak cross-veins, no calibrated scale or sheath view, and unresolved distinction from *H. ovalis*. Historical review also kept these groups on hold.

Also checked the root historical manifest and the 24 SeagrassSpotter leads. None supplies a clear, independently verified observation with reusable source terms. The gap is real availability, not just local file count.

### Cymodocea serrulata

Baseline: 53 training originals from 35 independent groups. Proposed additions: **none**.

All 49 cached observations with current *Oceana serrulata* (audit-normalized to *Cymodocea serrulata*) are already in V2. One additional `(all)`-folder file is an exact `duplicate_copy` of `111311525_1_inat.jpeg`. The three historically eligible source photos (`111311525/187895149`, `251643954/450305389`, `358864294/654706957`) are already in V2 train. Two raw reference images have no source observation or photo metadata. C. serrulata is not the binding coverage gap.

Per-candidate source, species evidence, group, and duplicate checks are recorded in the proposed manifest under `coverage_review`.

## 4. Verification checks

- Source-label consistency: **9,765 retained crops checked**, 0 species mismatches, 0 group/split mismatches, 0 unresolved source-label disagreements, 0 missing source rows. The 40 held crops are excluded; the 8 corrected crops match their corrected source.
- Split separation: **0** observation-group overlaps, **0** SHA-256 overlaps, **0** path overlaps between train, validation, and test; **0** exact-link clusters crossing splits; **0** near-duplicate pairs under the existing thresholds.
- Reserved and baseline counts: 471 test photos and 382 validation photos remain in the proposal; test photos have no crop or feature rows.
- Per-species candidate counts before (after the existing training hold) and after the proposal:

| Species | Train photos before → after | Train groups before → after | Train crops before → after |
|---|---:|---:|---:|
| Cymodocea rotundata | 95 → 95 | 65 → 65 | 284 → 284 |
| Cymodocea serrulata | 53 → 53 | 35 → 35 | 132 → 132 |
| Enhalus acoroides | 467 → 466 | 305 → 304 | 1,874 → 1,866 |
| Halodule pinifolia | 46 → 46 | 26 → 26 | 99 → 99 |
| Halodule uninervis | 262 → 262 | 143 → 143 | 1,288 → 1,288 |
| Halophila minor | 9 → 9 | 5 → 5 | 25 → 25 |
| Halophila ovalis | 451 → 445 | 236 → 232 | 2,478 → 2,438 |
| Syringodium isoetifolium | 118 → 118 | 64 → 64 | 242 → 242 |
| Thalassia hemprichii | 534 → 535 | 314 → 315 | 3,383 → 3,391 |

Candidate training totals: 2,035 → 2,029 originals and 9,805 → 9,765 crops. Validation (382) and test (471) are unchanged.

## 5. Cases still needing a human decision

1. The eight *Halophila major* source disagreements listed above: a cited specialist/taxonomic review is needed before either excluding them as outside-list photos or keeping them with evidence.
2. *Halophila minor* coverage: obtain clear, independently verified photos from new observations; none are available in the current collection.
3. Approval of the proposal itself: accept or reject the held originals/crops and the *Enhalus acoroides* → *Thalassia hemprichii* correction. Until approved, no existing label, manifest, crop, split, feature file, checkpoint, or Phase 4 output changes.

## 6. Evidence and augmentation pilot

The [cached label audit](../audit/labels/source-label-flags.json) confirms exact photo and photo URL ID matches for all nine discrepancies. For the eight *H. ovalis* folder labels that disagree with the cached *H. major* identification, four source records are Research Grade and four are Needs ID. This documents a difference between the downloaded folder label and the cached identification. The reason for that difference remains unresolved. The six training photos and their 40 crops are proposed temporary holds, and the two validation photos remain flagged.

The staged correction for [observation 362276411](https://www.inaturalist.org/observations/362276411), photo `661213811`, has stronger support. Both current identifiers agree on *Thalassia hemprichii*, and the older *Enhalus acoroides* ID is non-current. Approve that correction together with its eight crops when materializing the separate candidate dataset.

The [augmentation script](../../src/augment_halophila_minor.py) generates four photometric variants per eligible *H. minor* training original. Brightness and contrast each vary independently by 10%. Its [local manifest](../processed/augmentation/halophila-minor/manifest.json) records 36 variants from nine originals in five observation groups, with source and output hashes. These variants add no independent observations and remain outside the existing Phase 4 inputs. To measure their effect, compare the same candidate dataset with and without augmentation using identical SVM settings and the existing full-photo validation set. Report *H. minor* recall with its support of three photos from two groups, alongside overall macro F1 and accuracy. The full-grid recommendation remains HOLD.

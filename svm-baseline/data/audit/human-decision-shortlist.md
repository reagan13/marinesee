# Human decision shortlist

Do not apply any item automatically. Labels remain intact for this audit.

## Gallery

Open `gallery/index.html`. The nine remaining species disagreements are first in `gallery/gallery-cases.json`; all other uncertainty flags stay available below them. Current case order:

1. Source-label conflicts — 9 cases: 8 `Halophila ovalis` -> `Halophila major`, 1 `Enhalus acoroides` -> `Thalassia hemprichii`
2. Priority 12 missed rare photos
3. Paired framing examples
4. Cleanlab OOF label review
5. Original image quality flags
6. Other source record flags
7. Crop coverage examples

The gallery shows the raw source taxon and the normalized source taxon for every affected case.

## Taxonomy normalization already applied in the audit

Kew Plants of the World Online accepts *Oceana serrulata* and lists *Cymodocea serrulata* as a homotypic synonym ([Kew POWO `Oceana serrulata`](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:77183513-1); inverse [Kew POWO `Cymodocea serrulata`](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:602938-1)). The audit compares `Oceana serrulata` as the locked study label `Cymodocea serrulata` before checking for disagreement.

- 87 synonym-only flags are cleared: no `source_label_disagreement` and no `source_species_outside_locked_list` for those rows.
- Raw and normalized names for all 87 photos are in `labels/source-name-normalizations.json` and `.csv`, with `comparison_only=true` and `label_changed=false`.
- Total `source_label_disagreement` flags fell from 96 to 9. This is not an open decision and no species label was changed.

## Decisions

1. Eight species disagreements: `Halophila ovalis` vs `Halophila major`
   - Species-rank source ID is `Halophila major`; working label is `Halophila ovalis`.
   - Observation/photo pairs: `171771630`/`298103372` (validation), `178343336`/`310320207` and `178343336`/`310320222` (train), `334466477`/`607397073` (validation), `4384157`/`5260485`, `4776354`/`5817261`, `4776354`/`5817262`, and `80321418`/`131639138` (train).
   - Keep all eight for review. Decision needed: accept the source species after a cited taxonomy/spec update, or keep the locked working label.

2. One species disagreement staged for verification: `Enhalus acoroides` -> `Thalassia hemprichii`
   - `assets/species/Seagrass/Enhalus acoroides dataset (all)/inaturalist/362276411_1_inat.jpg`
   - Observation `362276411`, photo `661213811`, split `train`.
   - Status is `staged_not_applied`. Decision needed before any relabel.

3. Priority 12 missed rare photos
   - Gallery category after the nine conflicts. Review the grid 17 predictions and the source evidence before changing any label.

4. One exact-photo uncertainty
   - `assets/species/Seagrass/Halodule uninervis dataset (all)/inaturalist/277690202_2_inat.jpeg`
   - Observation `277690202`, photo `498611740`.
   - Working and source label both `Halodule uninervis`, but exact photo ID match is uncertain.
   - Decision needed: verify the photo against the observation before treating the source match as evidence.

5. Higher-taxon-only source IDs
   - 27 photos have order/family/state-of-matter IDs such as `Alismatales`, `Hydrocharitaceae`, `Cymodoceaceae`, or `Life`.
   - 18 of those also have an identification conflict flag.
   - Do not relabel from higher-taxon IDs. Decision needed only if the owner wants these excluded from source-label evidence.

6. Below-species source IDs
   - 25 photos have `Halophila ovalis ovalis` or similar subspecies IDs.
   - Decision needed: fold to locked `Halophila ovalis`, or leave as source-only evidence. No label change was staged.

7. Paired framing examples
   - 47 validation observation groups have multiple photos; 24 changed outcome under grid 17.
   - Decision needed: decide whether framing diversity should be represented in training before any preprocessing pilot is promoted. Current pilots do not support a change.

8. Cleanlab OOF label review
   - 100 training photos flagged by group-wise OOF SVM + Cleanlab.
   - The baseline SVM is weak (OOF accuracy 0.3361), so these are a review queue, not proof of label errors.
   - Decision needed: inspect the top gallery cases and keep or reject them as label review candidates.

## Automated checks already completed

- 1,729 unique iNaturalist observations read from the local cache; no network refresh and no missing source records.
- 2,918 manifest label rows checked; 2,889 split photos covered.
- 87 source names normalized for audit comparison only; 96 -> 9 source-label conflicts; 8 source IDs remain outside the locked list.
- One `Enhalus acoroides` -> `Thalassia hemprichii` correction staged with `staged_not_applied`.
- 2,418 originals checked; 9,805 approved crops checked; 382 validation predictions checked.
- 0 near-duplicate pairs under existing `dhash`/`phash` thresholds.
- 366 gallery cases generated, with the nine remaining species disagreements first.

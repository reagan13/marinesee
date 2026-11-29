# Observation-Complete Dataset Selection and Grouped-Split Methodology Proposal

**Date:** 2026-11-20  
**Status:** PROPOSAL ONLY — REVIEW_REQUIRED  
**Decision under review:** Decision B, rebuild an observation-complete candidate selection pool  
**Scope:** read-only methodological investigation and recommendation; no implementation

## Evidence labels

- **[VERIFIED]** Confirmed from source code, frozen manifests, metadata, reports, or read-only parsing performed for this audit.
- **[RECOMMENDED]** Proposed policy for approval; not applied.
- **[ASSUMPTION]** Needed for planning but not independently proven.
- **[UNVERIFIED]** Not checked, not visually inspected, or not derivable from available text data.
- **[OPEN DECISION]** Requires explicit approval before implementation.

---

## 1. Executive summary

- **[VERIFIED]** The current 1,632-image dataset was produced by: scope/variant filtering → image-level QC/habitat rejection with a class-minimum waiver → exact-byte deduplication → a file-level 400-image-per-class cap → an image-level stratified 70/15/15 split with seed 42.
- **[VERIFIED]** Observation IDs are recoverable for every local image from filenames and per-folder `metadata.csv`; all 2,175 locally listed rows and all 1,632 selected rows matched metadata, with filename and metadata observation IDs agreeing.
- **[VERIFIED]** The frozen selected pool contains 1,632 images in 1,034 single-label observation groups. 171 observations cross current split boundaries, involving 600 images.
- **[VERIFIED]** The selected pool is not observation-complete: 139 selected observations have QC/passing siblings dropped only by the file-level cap; 47 have QC/habitat-excluded siblings; 3 have exact-duplicate siblings. 240 observations have no selected image.
- **[VERIFIED]** Removing only the arbitrary file-level cap yields 2,058 eligible images in 1,230 observation groups under the existing QC/habitat/exact-duplicate rules. Habitat-only and duplicate-only excluded observations remain ineligible.
- **[RECOMMENDED]** Adopt Decision B with a strict distinction between observation-level selection and image-level eligibility: a selected observation contributes every locally present image that passes the existing approved eligibility rules; ineligible images stay excluded with recorded reasons. Capped images are not restored merely because they were capped; they become candidates only because they independently pass the unchanged eligibility rules under a cap-free, group-complete policy.
- **[RECOMMENDED]** Do not impose a class cap by default. If a runtime budget later makes a cap necessary, use an approved group-level/image-budget cap that never splits an observation.
- **[RECOMMENDED]** Use an atomic split unit of observation group plus any approved confirmed near-duplicate constraint. Allocate groups with a deterministic, class-aware multi-objective allocator; use `StratifiedGroupKFold` only as a comparator/reasonableness check.
- **[VERIFIED]** The existing threshold-8 dHash audit found 9 groups: 7 same-observation and 2 cross-observation. One cross-observation pair is also cross-label and includes an image from the original official test partition.
- **[UNVERIFIED]** No visual inspection of the dHash pairs was possible in this audit. They remain similarity candidates, not confirmed duplicates.
- **[RECOMMENDED]** Do not finalize an official grouped split until the two cross-observation pairs are reviewed and a duplicate-constraint decision is recorded.
- **[RECOMMENDED]** Keep the original image-level manifest, official test partition, and one-time official result untouched. Create a new grouped protocol identity and a new grouped test identity with separate provenance.

---

## 2. Read-only confirmation

- **[VERIFIED]** The only file created by this task is the required report at `reports/GROUPED_EVALUATION_METHODOLOGY_PROPOSAL.md`.
- **[VERIFIED]** No source file, dataset file, manifest, split, model, feature definition, augmentation recipe, or SVM parameter was modified.
- **[VERIFIED]** No split was generated; no model was retrained; no model evaluation was run.
- **[VERIFIED]** The original official test images under the Phase 6 test partition were not opened or scored. `ml/artifacts/candidates/phase-06/official_test/**` was not used for a new evaluation.
- **[VERIFIED]** Near-duplicate review used stored report/manifest text only. No image bytes were opened for visual inspection.
- **[VERIFIED]** Pre-existing working-tree items were left untouched: modified `.gitignore` and `app/pubspec.lock`; untracked `app/assets/models-3d/thalassia_hemprichii_lesson.old-picture.mp4`, `docs/23-handoff-context.md`, `reports/GROUPED_SPLIT_FEASIBILITY_AUDIT.md`, and `reports/ML_HANDOVER_REPORT.md`.
- **[UNVERIFIED]** No formal test suite was executed, because no code was changed.

---

## 3. Verified current dataset-selection methodology

### 3.1 Frozen inputs and scope

- **[VERIFIED]** Data root: `D:\pepot\marinesee\assets\species\Seagrass`.
- **[VERIFIED]** Governing manifest: `ml/artifacts/candidates/phase-01/split_manifest.json`.
  - canonical `manifest_sha256`: `6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8`
  - raw file SHA-256: `493bbf3d2279675df93d2e808e62c7db21e9e4bb29c9d8b9328c84acfe809cf8`
  - `split_fingerprint`: `54502bc7fa7bac17ad75086fa685477cab1cd1489d36946451ea473f741127cf`
- **[VERIFIED]** Nine study species are defined in `ml/src/dataset_contract.py:9-19`; eight are trainable because *Thalassia hemprichii* is held out at `dataset_contract.py:21-27`.
- **[VERIFIED]** The `all` variant is used; `research-grade`, `- Copy`, extra taxa, and nested wrong-class folders are excluded by `dataset_contract.py:29-30`, `:62-92` and `preprocess.py:77-99`.

### 3.2 Selection order

The current order is verified from code and manifest counts:

1. **[VERIFIED]** `list_labeled_images()` sorts root folders case-insensitively and returns only `(path, slug)` pairs (`ml/src/preprocess.py:77-99`). Observation IDs are already dropped here.
2. **[VERIFIED]** `select_leaf_frames()` applies image QC, an optional habitat waiver, then exact-byte deduplication (`ml/src/select_frames.py:55-127`).
3. **[VERIFIED]** `cap_per_class()` randomly selects at most 400 files per class using `numpy.random.default_rng(42)` (`ml/src/preprocess.py:56-74`).
4. **[VERIFIED]** `split_labels()` performs two image-level stratified `train_test_split` calls with `random_state=42` and no `groups` argument (`ml/src/split.py:10-30`).
5. **[VERIFIED]** The manifest builder records per-file decisions and hashes but has no observation ID field (`ml/experiments/seagrass_ml/common/manifest.py:159-170`).

### 3.3 QC, habitat, and duplicate rules

- **[VERIFIED]** `preprocess.py:45-53` and `:168-181` define:
  - unreadable → `unreadable`
  - width or height `< 64` → `too_small`
  - pixel standard deviation `< 8.0` → `low_contrast`
  - sky fraction `>= 0.50` and plant fraction `< 0.02` → `habitat`
- **[VERIFIED]** A low green mask alone does not reject; brown and pale blades are deliberately retained (`preprocess.py:47-49`, `:196-199`).
- **[VERIFIED]** If a class has fewer than 15 images with no QC reason, all habitat rows for that class are waived; `too_small` and `low_contrast` are never waived (`select_frames.py:81-95`).
- **[VERIFIED]** Exact duplicates are removed by SHA-256 over file bytes; files are sorted by `(label, lowercase path)` and the first per digest is kept (`select_frames.py:25-48`).
- **[VERIFIED]** No habitat waiver was used in the frozen run: `habitat_waived_slugs: []`.

### 3.4 Frozen counts

- **[VERIFIED]** `listed 2,175`; `kept_after_dedup 2,058`; `duplicates_dropped 11`; `after_cap 1,632`.
- **[VERIFIED]** Per-file decisions: `selected 1,632`, `capped 426`, `habitat 106`, `duplicate 11`.
- **[VERIFIED]** Image-level split: `train 1,142`, `val 245`, `test 245`.
- **[VERIFIED]** Per-class selected counts:

| Class | Listed | After QC + exact dedup | Selected after cap |
|---|---:|---:|---:|
| `cymodocea_rotundata` | 158 | 149 | 149 |
| `cymodocea_serrulata` | 87 | 84 | 84 |
| `enhalus_acoroides` | 666 | 634 | 400 |
| `halodule_pinifolia` | 85 | 75 | 75 |
| `halodule_uninervis` | 375 | 347 | 347 |
| `halophila_minor` | 24 | 23 | 23 |
| `halophila_ovalis` | 619 | 592 | 400 |
| `syringodium_isoetifolium` | 161 | 154 | 154 |

- **[VERIFIED]** The original official image-level test was scored once: raw accuracy `0.493877551`, raw macro F1 `0.405689567`, accepted accuracy `0.6000` at `0.591836735` coverage with threshold `0.44`. The 85% study line remains UNMET.

---

## 4. Observation completeness findings

### 4.1 Group key availability

- **[VERIFIED]** Filenames follow `<observation>_<photo>_inat.<ext>`; regex `^(\d+)_(\d+)_inat\.[A-Za-z0-9]+$` matched all 2,175 local rows.
- **[VERIFIED]** All 2,175 local rows and all 1,632 selected rows matched exactly one metadata row by dataset folder plus filename.
- **[VERIFIED]** Filename observation ID and metadata `observation` agree on all 2,175 local rows; filename photo index and metadata `photo_index` agree on all rows.
- **[VERIFIED]** Observation IDs must be treated as strings, not integers.
- **[VERIFIED]** All 1,034 selected observation groups are single-label; 0 observations contain conflicting `label_slug` values.

### 4.2 Leakage in the frozen selection

- **[VERIFIED]** 1,632 selected images form 1,034 observation groups.
- **[VERIFIED]** 171 observations cross split boundaries, involving 600 selected images.
- **[VERIFIED]** Cross-split combinations:
  - `test|train`: 67 observations
  - `train|val`: 64
  - `test|train|val`: 30
  - `test|val`: 10
- **[VERIFIED]** Per-class cross-split observations/images:

| Class | Cross-split obs | Images involved |
|---|---:|---:|
| `cymodocea_rotundata` | 17 | 58 |
| `cymodocea_serrulata` | 8 | 40 |
| `enhalus_acoroides` | 31 | 88 |
| `halodule_pinifolia` | 13 | 49 |
| `halodule_uninervis` | 38 | 144 |
| `halophila_minor` | 3 | 7 |
| `halophila_ovalis` | 43 | 151 |
| `syringodium_isoetifolium` | 18 | 63 |

### 4.3 Partial observations and omitted siblings

- **[VERIFIED]** 173 selected observations have at least one locally present sibling omitted by a selection or eligibility rule; categories overlap.
- **[VERIFIED]** 139 selected observations have 212 siblings dropped only by the file-level 400 cap. These siblings pass current QC and exact-duplicate rules.
- **[VERIFIED]** 47 selected observations have 56 habitat/QC-excluded siblings. Under the current rules these are ineligible and must not be restored.
- **[VERIFIED]** 3 selected observations have exact-byte-duplicate siblings. These must not independently contribute as separate samples.
- **[VERIFIED]** Exact duplicated sibling paths:
  - `Cymodocea serrulata dataset (all)\inaturalist\111311525_8_inat.jpeg`
  - `Halophila ovalis dataset (all)\inaturalist\61426326_3_inat.jpg`
  - `Syringodium isoetifolium dataset (all)\inaturalist\166419261_2_inat.jpg`
- **[VERIFIED]** 240 observations have no selected image:
  - 194 all-capped (211 images)
  - 41 all-habitat (48 images)
  - 2 mixed capped+habitat (5 images)
  - 3 all-duplicate (8 images)

### 4.4 Practicality of a group-complete rebuild

- **[VERIFIED]** Under the existing eligibility rules and no file-level cap, the local candidate pool is 2,058 images in 1,230 observation groups.
- **[VERIFIED]** That pool equals the 1,632 selected images plus the 426 cap-omitted images. The 106 habitat and 11 exact-duplicate exclusions remain excluded.
- **[VERIFIED]** 1,230 eligible observations contain no cross-label observations.
- **[VERIFIED]** Group sizes in the eligible pool range from 1 to 25, with median 1. Variable group size is the main reason image and group proportions cannot both be exact.
- **[RECOMMENDED]** Group-complete selection is practical for the local dataset. It requires a new selection ledger and a new grouped split; it does not require new QC criteria.
- **[RECOMMENDED]** Do not restore habitat-only or duplicate-only observations. Do not treat cap status alone as an eligibility criterion.

---

## 5. Image eligibility and QC analysis

### 5.1 Rules that should remain

| Rule | Current basis | Recommendation |
|---|---|---|
| Study folder/variant scope | `dataset_contract.py`; `all`, eight trainable slugs | **[RECOMMENDED]** Keep unchanged. |
| iNaturalist source folder | selected rows all have `source_folder = inaturalist` | **[RECOMMENDED]** Keep; record source in ledger. |
| Supported image suffix | `dataset_contract.py:54` | **[RECOMMENDED]** Keep. |
| Unreadable / too small / low contrast | `preprocess.py:168-181` | **[RECOMMENDED]** Keep unchanged; apply per image before observation selection. |
| Habitat rule: sky ≥ 0.50 and plant < 0.02 | `preprocess.py:49-50`, `:178-180` | **[RECOMMENDED]** Keep unchanged; no new habitat rule without a cited decision. |
| Class-minimum habitat waiver | `select_frames.py:81-95` | **[RECOMMENDED]** Keep existing behavior and record whether it fired; no waiver fired in the frozen run. |
| Exact-byte dedup by SHA-256 | `select_frames.py:25-48` | **[RECOMMENDED]** Keep the rule that exact bytes contribute only once; review canonical choice because current order is label-biased. |

### 5.2 Required distinction of four concepts

- **[RECOMMENDED] Observation-level selection:** the unit chosen or not chosen for the dataset is the observation ID, never an individual photo.
- **[RECOMMENDED] Individual-image eligibility:** scope, decodability, size, contrast, habitat, and exact-duplicate status are evaluated per image before group selection.
- **[RECOMMENDED] Observation-level inclusion/exclusion:** an observation enters the candidate pool if it has at least one eligible image and no approved group-level exclusion. A fully habitat-only or fully duplicate-only observation stays excluded with reason.
- **[RECOMMENDED] Individual-image exclusions within an included observation:** ineligible images remain excluded but are recorded against the same observation ID; they are not used as independent training/evaluation samples.

### 5.3 Rules that can split observations today

- **[VERIFIED]** `cap_per_class()` samples individual files, so it partially represented 139 selected observations and fully excluded 196 observations that had eligible images.
- **[VERIFIED]** `split_labels()` has no group argument, so it placed images from 171 observations into multiple partitions.
- **[VERIFIED]** Exact dedup is global and keeps one file per SHA-256 by `(label, path)` order. It does not place the same bytes in two splits, but it can leave one observation represented while a duplicate-bearing observation is not, and 3 exact-duplicate groups span different labels.
- **[VERIFIED]** The pipeline drops observation IDs at listing and manifest creation, so it cannot currently detect or prevent these splits.

---

## 6. Proposed observation-level selection policy

1. **[RECOMMENDED] Freeze inputs.** Record data root, source manifest hashes, metadata file hashes, source-code commit, and selection-policy version before building the new ledger.
2. **[RECOMMENDED] Ingest source metadata.** Parse observation ID and photo index from filename, verify against `metadata.csv` by exact folder plus filename, and keep IDs as strings.
3. **[RECOMMENDED] Apply image eligibility first.** Apply the existing scope, variant, decodability, size, contrast, habitat, waiver, and exact-byte rules unchanged. Record one reason per excluded image.
4. **[RECOMMENDED] Form observation groups.** Group all eligible local images by observation ID. A group may contain one or more eligible images.
5. **[RECOMMENDED] Decide inclusion at group level.** Include a group if it has at least one eligible image and no approved group-level exclusion. Exclude fully ineligible groups with an explicit reason.
6. **[RECOMMENDED] Enforce completeness.** For every included group, include all eligible local images. Never apply a per-image cap inside an included group.
7. **[RECOMMENDED] Handle exact duplicates canonically.** Keep one representative per SHA-256 globally. Record all duplicate relationships and the canonical choice. Dropped exact bytes do not independently contribute.
8. **[RECOMMENDED] Record cross-label exact duplicates.** Three exact-byte groups currently span different folder labels. They require an explicit canonicalization decision; do not silently treat folder label as the tie-breaker without documenting it.
9. **[RECOMMENDED] Do not silently exclude any class or observation.** Every exclusion appears in the ledger with reason and policy version.

### Proposed selection ledger fields

- `policy_version`, `policy_sha256`, `source_manifest_sha256`, `source_split_fingerprint`
- `observation_id`, `label_slug`, `source_folder`, `variant`
- `source_images`: all local paths, photo indexes, file SHA-256 values, metadata URLs, quality grades, licenses
- `eligible_images`: paths and hashes that pass the approved rules
- `excluded_images`: paths, hashes, reason codes, and whether the exclusion is image-level or group-level
- `selection_decision`: `selected` or `excluded`
- `selection_rationale`: e.g. `has_eligible_image`, `all_habitat`, `all_exact_duplicate`, `out_of_scope`
- `duplicate_relationships`: exact SHA-256 group ID, canonical representative, near-duplicate candidate IDs, status
- `split_assignment`: added later by the grouped allocator, not by the selection ledger
- `selection_policy_version` and generation timestamp/run ID

---

## 7. Class-cap analysis

- **[VERIFIED]** The only capped classes are `enhalus_acoroides` (634 → 400) and `halophila_ovalis` (592 → 400).
- **[VERIFIED]** The cap was introduced for runtime control, not as a scientific class-balance rule (`preprocess.py:61`).
- **[VERIFIED]** A file-level cap caused partial observations and fully excluded eligible observations; it is incompatible with group-complete selection.
- **[RECOMMENDED] No class cap by default.** The cap-free eligible pool is 2,058 images in 1,230 groups, which is tractable for handcrafted-feature SVM training subject to a runtime check.
- **[RECOMMENDED] Do not automatically replace the file cap with a group cap.** A group cap must be justified by a measured runtime budget and approved before split generation.
- **[RECOMMENDED] If a cap is later required**, use a deterministic group-level budget:
  1. reserve at least the minimum approved group count per class and split;
  2. choose whole observation groups only;
  3. prefer groups that improve per-class image/group balance;
  4. never split a group to hit an image count;
  5. record every capped-out group and reason.
- **[OPEN DECISION]** Whether the project accepts the runtime of the 2,058-image candidate pool without any cap.

---

## 8. Per-class observation availability

### 8.1 Frozen selected pool

| Class | Images | Obs | One-image obs | Max group size |
|---|---:|---:|---:|---:|
| `cymodocea_rotundata` | 149 | 90 | 64 | 9 |
| `cymodocea_serrulata` | 84 | 47 | 35 | 10 |
| `enhalus_acoroides` | 400 | 299 | 238 | 11 |
| `halodule_pinifolia` | 75 | 36 | 21 | 9 |
| `halodule_uninervis` | 347 | 199 | 136 | 18 |
| `halophila_minor` | 23 | 15 | 8 | 3 |
| `halophila_ovalis` | 400 | 259 | 190 | 18 |
| `syringodium_isoetifolium` | 154 | 89 | 58 | 17 |
| **Total** | **1,632** | **1,034** | **750** | **18** |

### 8.2 Cap-free eligible candidate pool

| Class | Eligible images | Obs | Approx. 70/15/15 group target | Max group size |
|---|---:|---:|---:|---:|
| `cymodocea_rotundata` | 149 | 90 | 63 / 14 / 14 | 9 |
| `cymodocea_serrulata` | 84 | 47 | 33 / 7 / 7 | 10 |
| `enhalus_acoroides` | 634 | 420 | 294 / 63 / 63 | 25 |
| `halodule_pinifolia` | 75 | 36 | 25 / 5 / 5 | 9 |
| `halodule_uninervis` | 347 | 199 | 139 / 30 / 30 | 18 |
| `halophila_minor` | 23 | 15 | 10–11 / 2 / 2 | 3 |
| `halophila_ovalis` | 592 | 334 | 234 / 50 / 50 | 19 |
| `syringodium_isoetifolium` | 154 | 89 | 62 / 13 / 13 | 17 |
| **Total** | **2,058** | **1,230** | **861 / 185 / 185** | **25** |

- **[VERIFIED]** All eight trainable classes have enough eligible groups to appear in all three partitions.
- **[VERIFIED]** The cap-free pool adds 196 observations that had eligible images but no selected image in the frozen pool.

---

## 9. Underrepresented class limitations

- **[VERIFIED]** *Halophila minor* is the smallest trainable class: 23 selected images in 15 groups; the cap-free pool is unchanged at 23 images in 15 groups.
- **[VERIFIED]** One *H. minor* observation in the local folder was excluded by habitat; it is not restored under the group-complete policy.
- **[VERIFIED]** *H. minor* group sizes are 1–3 images. A 70/15/15 group allocation gives approximately 10–11 train groups, 2 validation groups, and 2 test groups.
- **[RECOMMENDED]** Do not drop *H. minor* or relax its eligibility to inflate counts.
- **[RECOMMENDED]** Require at least 2 groups per class in validation and test where feasible; *H. minor* satisfies this minimally.
- **[RECOMMENDED]** Report exact *H. minor* group IDs and sizes in the split manifest and explicitly warn that per-class metrics for this class have very low support.
- **[RECOMMENDED]** No high-confidence scientific claim about *H. minor* performance should be made from 2 test groups.
- **[UNVERIFIED]** Statistical variance under a grouped split cannot be estimated from a single test partition.

---

## 10. Near-duplicate pair review

### 10.1 Audit implementation

- **[VERIFIED]** `ml/experiments/seagrass_ml/common/near_duplicate_audit.py:25-37` computes a 64-bit dHash from `load_prepared` output using PIL grayscale 9×8 resize and horizontal adjacent-pixel differences; Hamming distance is `(a ^ b).bit_count()`.
- **[VERIFIED]** The script is explicitly report-only and does not change splits (`near_duplicate_audit.py:1-4`, `:138`).
- **[VERIFIED]** `near_duplicate_audit_thr8.json` records 1,632 audited images, 9 groups, 5 cross-split groups, 10 items in cross-split groups, 8 same-label groups, and 1 cross-label group.
- **[VERIFIED]** 7 of 9 groups are same-observation and 2 are cross-observation. Distances below are derived from the stored dHash integers; hashes were not recomputed from image bytes.

### 10.2 Cross-observation cases requiring review

| # | File A | Obs A | Label A | Split A | File B | Obs B | Label B | Split B | dHash distance | Status |
|---|---|---|---|---|---|---|---|---:|---|
| 1 | `Enhalus acoroides dataset (all)\inaturalist\305510651_1_inat.jpg` | `305510651` | `enhalus_acoroides` | val | `Enhalus acoroides dataset (all)\inaturalist\388635752_2_inat.jpg` | `388635752` | `enhalus_acoroides` | train | 8 | **[UNVERIFIED]** |
| 2 | `Enhalus acoroides dataset (all)\inaturalist\330846955_1_inat.jpg` | `330846955` | `enhalus_acoroides` | test | `Halodule uninervis dataset (all)\inaturalist\19727455_2_inat.jpg` | `19727455` | `halodule_uninervis` | val | 7 | **[UNVERIFIED]** |

- **[VERIFIED]** Case 1 is same-label, cross-observation, and crosses val/train.
- **[VERIFIED]** Case 2 is cross-label, cross-observation, and crosses test/val. Its `enhalus_acoroides` member belongs to the original official test partition.
- **[UNVERIFIED]** Whether either pair shows the same underlying photograph, different views of one photograph, separate photos of the same plant, or a dHash false positive.
- **[UNVERIFIED]** Visual inspection was unavailable. No image bytes were opened. This report does not claim true duplicate status for either pair.
- **[VERIFIED]** Remaining dHash groups are same-observation and will be contained automatically by an observation-grouped split.
- **[VERIFIED]** No threshold above 8 was found or run.

### 10.3 Exact-byte duplicate context

- **[VERIFIED]** The frozen manifest contains 11 exact-byte SHA-256 groups, 22 files. 10 span different observations; 1 is within the same observation. 0 exact-byte duplicate groups remain among the 1,632 selected files.
- **[VERIFIED]** 3 exact-byte groups span different folder labels:
  - `cymodocea_rotundata` / `syringodium_isoetifolium`
  - `enhalus_acoroides` / `syringodium_isoetifolium`
  - `halodule_pinifolia` / `halophila_ovalis`
- **[VERIFIED]** Current canonicalization keeps the first path in `(label, lowercase path)` order, which is deterministic but label-biased.
- **[RECOMMENDED]** Record exact-duplicate canonicalization explicitly and review cross-label cases rather than silently folding them into the alphabetically first label.

---

## 11. Duplicate-handling recommendation

- **[RECOMMENDED] Exact bytes:** keep one canonical representative per SHA-256; exclude all other copies from independent sampling; record the canonical rule and all excluded copies.
- **[RECOMMENDED] Cross-observation exact duplicates:** do not merge observations merely because one file is byte-identical. If the duplicate copy is excluded, the remaining observation can still contribute other eligible images; record the partial exclusion.
- **[RECOMMENDED] Confirmed near-duplicates:** if visual review confirms the same underlying photograph across observations, union those observations into one atomic split unit so the visual content cannot appear in both train and test.
- **[RECOMMENDED] False-positive near-duplicates:** do not union them. Record the review outcome and retain them as separate observations.
- **[RECOMMENDED] Cross-label duplicates:** require special review. If a cross-label dHash pair is confirmed to be the same photograph, the atomic unit is multi-label; record all labels and use a deterministic primary-label rule for allocation metrics only.
- **[RECOMMENDED] Unverified pairs:** do not use them in an official split. A dry run may apply them as provisional constraints only if labeled non-official.
- **[RECOMMENDED] Threshold:** retain threshold 8 for the current review because it is the audited threshold, but do not treat it as proof. No automatic merge of all dHash-8 matches.
- **[RECOMMENDED] Reproducibility:** store dHash report hash, threshold, review decision, reviewer identity/date, and resulting constraint list in provenance.

---

## 12. Grouped-split algorithm comparison

| Method | Group integrity | Class stratification | 70/15/15 fit | Few-group classes | Variable group sizes | Duplicate constraints | Auditability | Recommendation |
|---|---|---|---|---|---|---|---|---|
| Existing image-level `train_test_split` | No | Yes, per image | Direct | Existing behavior | Ignores groups | No | Existing manifest only | **[VERIFIED]** Not acceptable for leakage-resistant evaluation. |
| `GroupShuffleSplit` (sklearn 1.9.1) | Yes | No | Direct | Can omit small classes from val/test | Weak control | No external constraint | Simple seed | **[RECOMMENDED]** Comparator only. |
| `GroupKFold` (sklearn 1.9.1) | Yes | No | Not direct; k-fold boundaries | Can omit small classes | Weak control | No external constraint | Simple | **[RECOMMENDED]** Not primary. |
| `StratifiedGroupKFold` (sklearn 1.9.1) | Yes | Approximate, mainly on samples | Indirect | Still fragile at 15 groups | Large groups skew sample balance | No external constraint | Standard, reproducible | **[RECOMMENDED]** Independent reasonableness check, not direct producer. |
| `iterative-stratification` | N/A | N/A | N/A | N/A | N/A | N/A | Not installed | **[VERIFIED]** Do not add a dependency for this protocol. |
| Deterministic custom group allocation | Yes if implemented correctly | Yes, at group level | Direct | Explicit minimum constraints | Explicitly optimized | Can enforce union constraints | Full ledger and objective score | **[RECOMMENDED]** Primary method. |

- **[VERIFIED]** `sklearn 1.9.1`, `numpy 2.5.4`, `scipy 1.18.1`, `scikit-image 0.26.0`, `PIL 12.3.0`, and `joblib 1.6.0` were observed in the environment.
- **[VERIFIED]** No grouped splitter is currently used in the repository.
- **[RECOMMENDED]** A custom allocator is justified not merely to hit percentages, but because the required constraints—atomic duplicate unions, all-class presence, explicit small-class minima, and simultaneous group/image balance—are not directly supported by the available sklearn splitters.

---

## 13. Proposed measurable allocation objective

Let each atomic unit \(g\) be an observation group plus any approved confirmed-duplicate union. Let \(n_g\) be its eligible image count, \(c(g)\) its label set, and \(s(g)\in\{train,val,test\}\) its assigned split. Let \(p=(0.70,0.15,0.15)\).

Define:

- \(G_s\): fraction of atomic groups in split \(s\).
- \(I_s\): fraction of eligible images in split \(s\).
- \(G_{c,s}\): fraction of class \(c\) groups in split \(s\).
- \(I_{c,s}\): fraction of class \(c\) images in split \(s\).

Hard constraints:

1. Each atomic unit is assigned to exactly one split.
2. No observation or approved duplicate union appears in more than one split.
3. No file path or file SHA-256 appears in more than one split.
4. All eight trainable classes appear in all three splits.
5. Proposed minimum: at least 2 groups per class in validation and test where feasible, including *H. minor*.
6. Exact duplicate representatives are unique; duplicate relationships are recorded.
7. No allocation decision uses model predictions, features, validation metrics, or test data.

Soft objective:

\[
J =
4\sum_{c,s}(G_{c,s}-p_s)^2
+3\sum_{c,s}(I_{c,s}-p_s)^2
+2\sum_s(G_s-p_s)^2
+1\sum_s(I_s-p_s)^2
\]

with infinite penalty for violating any hard constraint.

- **[RECOMMENDED]** Priority rationale: per-class group balance is most important because it prevents class-specific group leakage and representation failure; per-class image balance is next because metrics are image-level; overall group balance is next; overall image balance is last because variable group sizes make exact image proportions impossible.
- **[RECOMMENDED]** Report all four deviation families separately even when minimizing one scalar \(J\).
- **[RECOMMENDED] Proposed initial tolerances, not yet accepted:** overall group and image deviations within ±0.03 absolute; per-class group deviations within ±0.05 for classes with at least 20 groups, with *H. minor* reported as best feasible.
- **[OPEN DECISION]** Approve the weights, hard minima, and tolerances before any split is generated.

---

## 14. Recommended allocation methodology

- **[RECOMMENDED]** Build atomic units before allocation: observation groups plus approved duplicate constraints.
- **[RECOMMENDED]** Use a stable ordering key derived from `protocol_id`, seed, and group ID rather than relying on filesystem order. Keep seed `42` in a new grouped-protocol config; do not mutate `SPLIT_SEED`.
- **[RECOMMENDED]** Assign groups with a deterministic greedy pass:
  1. process classes in slug order;
  2. within class, sort groups by size descending, then stable hash key;
  3. assign each whole group to the split with the largest remaining need under the objective and hard constraints;
  4. use seeded/hash tie-breaks only when scores tie.
- **[RECOMMENDED]** Follow with deterministic local improvement: consider moving or swapping whole groups only when \(J\) strictly decreases and no hard constraint is violated; cap iterations and record the stopping condition.
- **[RECOMMENDED]** Treat multi-label duplicate unions by counting them toward all their labels for class-presence checks; use a recorded deterministic primary-label rule for group-count stratification.
- **[RECOMMENDED]** Run `StratifiedGroupKFold` as a comparator and report whether the chosen allocation is materially different. Do not select the allocator based on model performance.
- **[RECOMMENDED]** Freeze the final grouped manifest and its hash before any training or grouped-test access.
- **[RECOMMENDED]** If an exact MILP solver is added later, reuse the same objective and hard constraints; the objective, not the heuristic, is the methodological commitment.

---

## 15. Proposed complete evaluation protocol

**Proposed protocol ID:** `GROUPED-OBS-2026-11-20` (not applied)  
**Proposed grouped test ID:** `grouped-test-2026-11-20` (not created)

1. **Approval:** record a new decision resolving Decision B, duplicate policy, allocation weights/tolerances, and grouped test identity.
2. **Freeze inputs:** record source manifest hashes, metadata hashes, dHash report hash, source code commit, environment versions, selection-policy version, and policy hash.
3. **Build selection ledger:** observation-complete, no file-level cap, all exclusions recorded.
4. **Resolve duplicates:** canonicalize exact bytes; review the two cross-observation dHash pairs; record confirmed/false-positive decisions.
5. **Build atomic groups:** observation IDs plus approved duplicate unions.
6. **Allocate groups:** deterministic class-aware allocator from section 14; no model information used.
7. **Validate allocation:** run integrity checks and comparator report; freeze grouped manifest only after all checks pass.
8. **Training-only augmentation:** apply augmentation only to grouped train rows. Validation and grouped test rows stay real. Keep the current augmentation recipe unless a separate approved decision changes it; record the resulting count changes.
9. **Validation-only model selection:** any future SVM tuning, feature selection, and retake-threshold fitting must use grouped train/validation only. The 0.44 threshold from the image-level protocol must not be reused without refitting or explicit justification.
10. **Freeze before test:** freeze model, feature spec, label map, threshold, manifest hash, and grouped test row hashes before any grouped-test access.
11. **Test isolation:** the grouped test partition has its own identity and provenance. It must not be used for hyperparameter tuning, augmentation decisions, feature selection, threshold optimization, or any other model-selection activity.
12. **One-shot grouped test:** if authorized later, score the grouped test once under a separate run ledger. Do not call the original `run_official --run` path.
13. **Original official test:** remain untouched. `runs_completed` remains 1; no official test image is loaded or scored again.
14. **Provenance:** store grouped manifest, selection ledger, duplicate decisions, split objective report, checks, run record, and hashes in a new artifact directory.
15. **Reporting:** report group-level and image-level proportions, per-class support, and limitations. Keep results separate from Phase 1–7 and from the original official result.
16. **App/evaluation forms:** no app change is implied; the 29 user statements and `docs/20-evaluation-gaps.md` statuses are not changed by this ML methodology.

---

## 16. Pipeline impact assessment

| Area | Current code/artifact | Future impact |
|---|---|---|
| Dataset scope | `ml/src/dataset_contract.py` | Reference only; keep eight trainable classes and `all` variant. |
| Image listing | `ml/src/preprocess.py::list_labeled_images` | New grouping wrapper must ingest metadata and preserve observation ID; do not edit frozen function. |
| QC/eligibility | `ml/src/preprocess.py::qc_path`; `ml/src/select_frames.py::select_leaf_frames` | Reuse thresholds/rules; add ledger reasons in new namespace. |
| Exact dedup | `ml/src/select_frames.py::drop_exact_duplicates` | Reuse SHA-256 rule; add canonicalization audit and cross-label review. |
| File-level cap | `ml/src/preprocess.py::cap_per_class` | Must not be used by grouped candidate pool; optional group-level cap only after approval. |
| Group ID handling | currently absent | New parser/validator for filename + metadata agreement. |
| Manifest | `ml/experiments/seagrass_ml/common/manifest.py` | New group-aware schema; existing schema/hashes remain frozen. |
| Split generation | `ml/src/split.py` | Keep frozen. Add new grouped allocator in new namespace. |
| Near-duplicate audit | `ml/experiments/seagrass_ml/common/near_duplicate_audit.py` | Keep report-only; add reviewed constraint list in new namespace. |
| Augmentation | `ml/src/augment.py` | Keep recipe; wrapper must preserve group metadata and train-only boundary. |
| Training | `ml/src/train_svm.py`, `train_curated.py`, experiment `config.py` files | New grouped experiment config pointing to new manifest; no core SVM change. |
| Test evaluation | `ml/experiments/seagrass_ml/evaluation/test_eval.py`, `run_official.py` | Do not call for grouped test; add separate one-shot grouped test ledger if authorized. |
| Provenance | `common/hashing.py`, `baseline/protection.py`, phase run records | Reuse patterns; add new grouped provenance and protect existing artifacts. |
| Integrity tests | `common/phase1_checks.py`, `common/consistency.py` | Add grouped checks; do not mutate existing checks. |
| Documentation | `docs/09-ml-pipeline.md`, `docs/22-project-status-report.md`, `reports/DECISIONS.md`, `data/README.md` | Update only after approval to point to grouped protocol; no app-evaluation doc changes. |
| App | `app/**` | No change required for dataset methodology. |

- **[RECOMMENDED]** Create a new namespace such as `ml/experiments/seagrass_ml/grouping/` and new artifacts under a new candidate directory, leaving Phase 1/Phase 6/v1/v2/v3 paths unchanged.

---

## 17. Proposed implementation sequence

1. **[RECOMMENDED]** Record a new decision resolving all open items and explicitly choosing Decision B.
2. **[RECOMMENDED]** Freeze and hash source manifest, metadata CSVs, duplicate reports, and code commit.
3. **[RECOMMENDED]** Implement and dry-run the observation-complete selection ledger builder. Do not generate splits yet.
4. **[RECOMMENDED]** Audit the ledger: counts, exclusions, completeness, class coverage, duplicate relationships, and metadata agreement.
5. **[RECOMMENDED]** Conduct controlled visual review of the two cross-observation dHash pairs under a rule that preserves original official test isolation.
6. **[RECOMMENDED]** Implement grouped allocator and integrity checks in the new namespace.
7. **[RECOMMENDED]** Produce a non-official dry-run split and comparator report; approve weights and tolerances before finalization.
8. **[RECOMMENDED]** Freeze the official grouped manifest with unique protocol/test IDs.
9. **[RECOMMENDED]** Only in a later authorized phase: train/tune on grouped train/validation, freeze model and threshold, then score grouped test once.
10. **[RECOMMENDED]** Publish grouped results as a separate experiment; never overwrite or reinterpret the original official test result.

---

## 18. Proposed acceptance criteria

- **AC-01 Inputs frozen:** source manifest hash and split fingerprint match the frozen values; metadata and dHash report hashes recorded.
- **AC-02 Metadata agreement:** every candidate row has a non-empty observation ID and photo index; filename and metadata agree.
- **AC-03 Eligibility ledger complete:** every local in-scope image has exactly one decision and reason.
- **AC-04 Group completeness:** every selected observation includes all eligible local images; no image-level cap remains.
- **AC-05 No ineligible restoration:** habitat, too-small, low-contrast, unreadable, and exact-duplicate-excluded images are not counted as independent samples.
- **AC-06 Class coverage:** all eight trainable classes appear in train, validation, and test at group level.
- **AC-07 Small class:** *H. minor* group IDs and sizes are listed by partition; no silent removal.
- **AC-08 Group integrity:** no observation or approved duplicate union appears in more than one split.
- **AC-09 File integrity:** no path or file SHA-256 appears in more than one split; exact bytes have one canonical representative.
- **AC-10 Duplicate review:** both cross-observation dHash pairs have a recorded status; unverified pairs do not enter an official split.
- **AC-11 Objective report:** group/image proportions and per-class group/image proportions are reported with the objective score.
- **AC-12 Tolerances:** approved overall and per-class tolerances are met, or the split is rejected and reallocated before any training.
- **AC-13 Determinism:** two independent rebuilds produce identical ledger hash, grouped manifest hash, split fingerprint, counts, and assignments.
- **AC-14 Comparator:** grouped allocator is compared with `StratifiedGroupKFold`; differences are documented.
- **AC-15 Augmentation boundary:** augmentation affects train only; validation and grouped test rows are never augmented.
- **AC-16 Test isolation:** original official test artifacts remain unchanged and `runs_completed` remains 1.
- **AC-17 Provenance:** new artifacts include protocol ID, grouped test ID, policy version, seed, allocator version, objective weights, source hashes, code commit, environment versions, and `official_test_untouched: true`.
- **AC-18 No silent scope change:** no ninth class, extra taxon, research-grade variant, or copy variant is introduced.
- **AC-19 No test-driven decisions:** grouped test is not read until model, features, threshold, and augmentation are frozen.
- **AC-20 Review status:** no claim of high user or model performance while unresolved rows remain open.

---

## 19. Risks and limitations

- **[VERIFIED]** The local dataset is a subset of Drive: relevant metadata CSVs list 3,105 rows but only 2,175 corresponding local images exist. D-004 remains OPEN.
- **[UNVERIFIED]** Folder-label biological correctness was not visually audited.
- **[UNVERIFIED]** The two cross-observation dHash pairs remain unreviewed; threshold 8 is a similarity signal, not proof.
- **[VERIFIED]** 3 exact-byte duplicate groups span different labels; canonicalization is currently label-biased.
- **[VERIFIED]** Group sizes range up to 25 in the cap-free pool, so exact image and group proportions cannot both hold.
- **[VERIFIED]** *H. minor* has only 15 eligible groups; test support will be small and unstable.
- **[ASSUMPTION]** Removing the cap is computationally acceptable. This must be checked before implementation approval.
- **[RECOMMENDED]** One grouped test partition cannot estimate variance; repeated grouped evaluation would need a separate protocol.
- **[RECOMMENDED]** Grouped results are not directly comparable to the original image-level official result.
- **[RECOMMENDED]** The original official test result and app evaluation statuses must not be restated as improved by this proposal.

---

## 20. Unresolved methodological decisions requiring approval

- **[OPEN DECISION]** Confirm Decision B and the cap-free candidate pool of 2,058 images / 1,230 observations.
- **[OPEN DECISION]** Approve retention of existing QC/habitat thresholds with no new criteria.
- **[OPEN DECISION]** Approve exact-duplicate canonicalization, especially the 3 cross-label exact-byte groups.
- **[OPEN DECISION]** Approve dHash threshold 8 as the reviewed candidate set and decide the two cross-observation cases.
- **[OPEN DECISION]** Decide how a confirmed cross-label duplicate union contributes to class strata.
- **[OPEN DECISION]** Approve allocation weights, hard minima, and tolerances.
- **[OPEN DECISION]** Approve the grouped protocol ID and grouped test ID.
- **[OPEN DECISION]** Approve the future one-shot grouped test access and its separation from the original official test.
- **[OPEN DECISION]** Decide whether to extend the same methodology to the full Drive dataset later; D-004 remains open.

---

## 21. Recommended next step

- **[RECOMMENDED]** Review and approve this proposal as a new decision record. The decision should explicitly answer every item in section 20, especially Decision B, duplicate handling, allocation objective weights/tolerances, and grouped test identity.
- **[RECOMMENDED]** After approval, authorize only the ledger-builder and integrity-check phase first. Do not generate a split, train, or evaluate until the ledger and duplicate decisions pass review.

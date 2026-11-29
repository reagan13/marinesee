# Observation-Grouped ML Evaluation — Read-Only Feasibility Audit

**Date:** 2026-11-20  
**Status:** REVIEW_REQUIRED — no grouped split implemented  
**Scope:** feasibility audit only; no retraining, no model evaluation, no dataset or split modification  
**Required decision before implementation:** approve grouped-split methodology and resolve the selection-pool questions in sections 6 and 16.

## 1. Executive summary

- **VERIFIED:** The current ML pipeline uses the local dataset root `D:\pepot\marinesee\assets\species\Seagrass`, `all` variant, eight trainable classes, `max_per_class=400`, seed `42`, and an image-level stratified `70/15/15` split.
- **VERIFIED:** The exact manifest currently governing the study is `ml/artifacts/candidates/phase-01/split_manifest.json`:
  - canonical `manifest_sha256`: `6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8`
  - raw file SHA-256: `493bbf3d2279675df93d2e808e62c7db21e9e4bb29c9d8b9328c84acfe809cf8`
  - path-independent `split_fingerprint`: `54502bc7fa7bac17ad75086fa685477cab1cd1489d36946451ea473f741127cf`
- **VERIFIED:** The previous audit's core leakage numbers are reproducible from the current manifest: `1632` selected images, `1034` unique observation groups, `171` observations crossing split boundaries, and `600` images in cross-split observations.
- **VERIFIED:** Observation IDs are available both in filenames and in per-folder `metadata.csv` files. All `1632` selected rows matched metadata by exact dataset folder plus filename; filename observation IDs and metadata observation IDs agree on all rows.
- **VERIFIED:** All selected observation groups are single-label: `0` observations contain images with conflicting labels.
- **VERIFIED:** Group-level class stratification is feasible for all eight trainable classes. The smallest class, `halophila_minor`, has `23` images in `15` observation groups, which is workable but fragile.
- **VERIFIED:** A material blocker must be resolved before implementation: the existing selected pool is not observation-complete. `139` selected observations have additional images removed by the 400-per-class cap, `47` selected observations have QC-excluded siblings, and `3` selected observations have exact-duplicate siblings. `240` observation groups are fully excluded from the selected pool.
- **RECOMMENDED:** Do not modify `ml/src/split.py` or repoint the frozen Phase 1 / Phase 6 / v3 artifacts. Add a new grouped protocol under a new experiment namespace and artifact directory.
- **RECOMMENDED:** Use a deterministic, class-stratified group allocation as the primary method, with observation groups as atomic units and dHash near-duplicate components unioned into those groups. Use `StratifiedGroupKFold` only as a comparison/check, not as the direct 70/15/15 producer.
- **RECOMMENDED:** Treat the new grouped test partition as a new evaluation partition with its own ID and provenance. The original image-level official test partition and its one-time result must remain untouched.

## 2. Audit scope and read-only confirmation

- **VERIFIED:** This audit inspected source code, manifests, metadata CSVs, reports, decisions, schemas, checks, and installed library availability.
- **VERIFIED:** No source files, dataset files, model files, split files, feature files, augmentation settings, or SVM parameters were modified.
- **VERIFIED:** No grouped split was generated. No model was retrained. No model evaluation was run.
- **VERIFIED:** No image bytes were opened for evaluation. Only text metadata, manifests, reports, and code were read.
- **VERIFIED:** The original official test images and `ml/artifacts/candidates/phase-06/official_test/` artifacts were not used for a new evaluation.
- **VERIFIED:** The only file created by this task is the required report at `reports/GROUPED_SPLIT_FEASIBILITY_AUDIT.md`.
- **VERIFIED:** Pre-existing working-tree items at audit start were `M .gitignore`, `M app/pubspec.lock`, and untracked `app/assets/models-3d/thalassia_hemprichii_lesson.old-picture.mp4`, `docs/23-handoff-context.md`, `reports/ML_HANDOVER_REPORT.md`. None were modified by this audit. The `docs/_stale/` folder and its files are gitignored from earlier unrelated work.
- **UNVERIFIED:** No formal test suite was executed as part of this audit.

## 3. Verified dataset overview

- **VERIFIED:** Data root: `D:\pepot\marinesee\assets\species\Seagrass`.
- **VERIFIED:** Current manifest: `ml/artifacts/candidates/phase-01/split_manifest.json`.
- **VERIFIED:** Manifest schema version `1.0`; variant `all`; seed `42`; `max_per_class=400`; habitat thresholds `sky_fraction=0.5`, `max_plant_fraction=0.02`; `min_kept_per_class=15`.
- **VERIFIED:** Trainable classes in the manifest:
  - `cymodocea_rotundata`
  - `cymodocea_serrulata`
  - `enhalus_acoroides`
  - `halodule_pinifolia`
  - `halodule_uninervis`
  - `halophila_minor`
  - `halophila_ovalis`
  - `syringodium_isoetifolium`
- **VERIFIED:** `thalassia_hemprichii` is a study species but held out from training per `ml/src/dataset_contract.py:21-27` and decision `D-001`.
- **VERIFIED:** Manifest counts: `listed 2175`, `kept_after_dedup 2058`, `duplicates_dropped 11`, `after_cap 1632`, `train 1142`, `val 245`, `test 245`.
- **VERIFIED:** Per-file decision totals: `selected 1632`, `habitat 106`, `duplicate 11`, `capped 426`. The earlier `skipped 117` equals habitat `106` plus duplicate `11`; capped files are separate from QC/duplicate skips.
- **VERIFIED:** Source folder for all selected rows is `inaturalist`. Paths follow `<Species folder>/inaturalist/<observation>_<photo>_inat.<ext>`.
- **VERIFIED:** Metadata exists in 18 `metadata.csv` files under `assets/species/Seagrass/**/metadata.csv`.
- **VERIFIED:** Selected quality-grade distribution under exact folder+filename matching: `research 757`, `needs_id 700`, `blank/None 149`, `casual 26`.
- **DOCUMENTED BUT NOT VERIFIED:** Phase 1 reproducibility check reports determinism PASS with two independent builds in `ml/artifacts/candidates/phase-01/phase1_checks_manifest.json`. This audit did not rerun the full manifest rebuild.

## 4. Observation ID extraction methodology

- **VERIFIED:** Filename pattern used and tested: `^(\d+)_(\d+)_inat\.[A-Za-z0-9]+$`.
  - Group 1 is the iNaturalist observation ID.
  - Group 2 is the photo index within that observation.
- **VERIFIED:** All `1632/1632` selected filenames match this pattern.
- **VERIFIED:** All `1632/1632` selected rows matched metadata exactly by dataset folder plus filename; there were `0` fallback-only matches and `0` missing metadata rows.
- **VERIFIED:** All metadata observation IDs are numeric strings; `1632/1632` are digits.
- **VERIFIED:** Filename observation ID equals metadata observation ID on `1632/1632` selected rows.
- **VERIFIED:** Filename photo index equals metadata `photo_index` on `1632/1632` selected rows.
- **VERIFIED:** No selected observation ID has leading zeros.
- **VERIFIED:** Observation ID lengths: `4 chars: 14`, `7 chars: 27`, `8 chars: 315`, `9 chars: 1276`; observed range `1966` to `394870081`.
- **VERIFIED:** `0` selected rows had ambiguous exact metadata matches.
- **RECOMMENDED:** Treat observation IDs as strings, not integers. Use `(observation_id, photo_index)` to identify files and `observation_id` as the group key.

## 5. Per-class image and unique-observation statistics

- **VERIFIED:** Global selected pool: `1632` images, `1034` unique observation groups.
- **VERIFIED:** Global images-per-observation distribution:
  - `1 image: 750 observations`
  - `2 images: 159`
  - `3 images: 69`
  - `4 images: 22`
  - `5 images: 9`
  - `6 images: 7`
  - `7 images: 4`
  - `8 images: 3`
  - `9 images: 4`
  - `10 images: 3`
  - `11 images: 1`
  - `17 images: 1`
  - `18 images: 2`
  - mean `1.578` images/group; median `1`.

| Class | Images | Unique obs | One-image obs | Multi-image obs | Min | Max | Mean | Median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `cymodocea_rotundata` | 149 | 90 | 64 | 26 | 1 | 9 | 1.656 | 1 |
| `cymodocea_serrulata` | 84 | 47 | 35 | 12 | 1 | 10 | 1.787 | 1 |
| `enhalus_acoroides` | 400 | 299 | 238 | 61 | 1 | 11 | 1.338 | 1 |
| `halodule_pinifolia` | 75 | 36 | 21 | 15 | 1 | 9 | 2.083 | 1 |
| `halodule_uninervis` | 347 | 199 | 136 | 63 | 1 | 18 | 1.744 | 1 |
| `halophila_minor` | 23 | 15 | 8 | 7 | 1 | 3 | 1.533 | 1 |
| `halophila_ovalis` | 400 | 259 | 190 | 69 | 1 | 18 | 1.544 | 1 |
| `syringodium_isoetifolium` | 154 | 89 | 58 | 31 | 1 | 17 | 1.730 | 1 |

- **VERIFIED:** Per-class group-size frequency:
  - `cymodocea_rotundata`: `{1:64, 2:11, 3:6, 4:5, 5:2, 6:1, 9:1}`
  - `cymodocea_serrulata`: `{1:35, 2:6, 3:3, 9:2, 10:1}`
  - `enhalus_acoroides`: `{1:238, 2:39, 3:14, 4:5, 5:1, 6:1, 11:1}`
  - `halodule_pinifolia`: `{1:21, 2:6, 3:4, 4:1, 5:1, 6:2, 9:1}`
  - `halodule_uninervis`: `{1:136, 2:33, 3:15, 4:7, 5:1, 6:1, 7:1, 8:2, 10:2, 18:1}`
  - `halophila_minor`: `{1:8, 2:6, 3:1}`
  - `halophila_ovalis`: `{1:190, 2:42, 3:14, 4:3, 5:4, 6:2, 7:2, 8:1, 18:1}`
  - `syringodium_isoetifolium`: `{1:58, 2:16, 3:12, 4:1, 7:1, 17:1}`

## 6. Group-level class distribution analysis

- **VERIFIED:** Observation IDs are strongly class-specific within the selected pool: `0` observations cross class labels.
- **VERIFIED:** Because groups are single-label, class-stratified allocation at the observation-group level is feasible.
- **VERIFIED:** Approximate group-count targets at `70/15/15` by class:

| Class | Groups | Approx train groups | Approx val groups | Approx test groups |
|---|---:|---:|---:|---:|
| `cymodocea_rotundata` | 90 | 63 | 14 | 14 |
| `cymodocea_serrulata` | 47 | 33 | 7 | 7 |
| `enhalus_acoroides` | 299 | 209 | 45 | 45 |
| `halodule_pinifolia` | 36 | 25 | 5 | 5 |
| `halodule_uninervis` | 199 | 139 | 30 | 30 |
| `halophila_minor` | 15 | 10 | 2 | 2 |
| `halophila_ovalis` | 259 | 181 | 39 | 39 |
| `syringodium_isoetifolium` | 89 | 62 | 13 | 13 |
| **Total** | **1034** | **724** | **155** | **155** |

- **VERIFIED:** `halophila_minor` has only `15` groups. Under a 15% group target, validation and test each receive roughly `2` groups; one 3-image group would be 13% of the class. This is feasible but statistically fragile.
- **VERIFIED:** Group count proportions and image count proportions cannot both be exact because group sizes range from `1` to `18`. Group integrity and class representation should take priority over exact image counts.
- **VERIFIED — BLOCKER:** The selected pool is not observation-complete:
  - `139` selected observations also have capped sibling images.
  - `47` selected observations also have QC/habitat-excluded sibling images.
  - `3` selected observations also have exact-duplicate sibling images.
  - `240` observation groups have no selected images at all.
  - These categories can overlap; they are not mutually exclusive.
- **UNVERIFIED:** Whether the study owner wants to (a) reuse the frozen `1632` selected rows with partial observations documented, or (b) rebuild a group-complete candidate pool before splitting. This decision changes dataset counts and must be made before implementation.

## 7. Conflicting-label and metadata findings

- **VERIFIED:** `0` observations contain images assigned to different `label_slug` values.
- **VERIFIED:** No label conflict was found in the selected pool.
- **VERIFIED:** Within selected observations, there are `0` observations with conflicting `source`, `quality_grade`, or `license` metadata.
- **VERIFIED:** `284` selected observations have different `url` values across their photos. This is expected because each photo has a distinct source URL; it is not a metadata conflict for grouping.
- **VERIFIED:** All selected rows matched metadata by the exact dataset folder from the manifest path plus the exact filename.
- **VERIFIED:** The metadata `observation` field is a numeric string and agrees with the filename-derived observation ID.
- **DOCUMENTED BUT NOT VERIFIED:** No visual confirmation was performed that each folder's images match the folder label. This audit does not claim biological label correctness.

## 8. Duplicate and near-duplicate findings

- **VERIFIED:** `ml/src/select_frames.py:33-48` removes exact duplicate files by SHA-256 before splitting.
- **VERIFIED:** The manifest contains `11` exact-byte duplicate hash groups (`22` files total), with one file selected and one dropped in each group.
- **VERIFIED:** Of the 11 exact-duplicate groups, `1` is within the same observation and `10` span different observations.
- **VERIFIED:** There are `0` exact-byte duplicate groups among the `1632` selected files.
- **VERIFIED:** There are `0` exact-byte duplicates across train/val/test.
- **VERIFIED:** dHash threshold `0` audit (`near_duplicate_audit_thr0.json`): `1632` audited, `0` groups, `0` cross-split groups.
- **VERIFIED:** dHash threshold `8` audit (`near_duplicate_audit_thr8.json`): `9` groups, `5` cross-split groups, `10` cross-split items, `8` same-label groups, `1` cross-label group.
- **VERIFIED:** Of the `5` cross-split dHash groups, `3` are within the same observation and `2` are across different observations.
- **VERIFIED:** Of all `9` dHash groups, `7` are same-observation and `2` are cross-observation.
- **VERIFIED:** `near_duplicate_audit.py:1-4` and `:138` explicitly state that the audit is report-only and does not change splits; `D-003` remains open.
- **UNVERIFIED:** No dHash audit at thresholds above `8` was found or run.
- **RECOMMENDED:** For the grouped protocol, treat approved dHash near-duplicate components as secondary grouping constraints. If two different observations are near-duplicates, union them into one atomic split unit rather than dropping either image silently.

## 9. Existing leakage findings

- **VERIFIED:** `ml/src/split.py:10-30` performs two image-level `train_test_split` calls with stratification by label and seed `42`. It has no `groups` argument and does not enforce observation separation.
- **VERIFIED:** Current leakage from the image-level manifest:
  - `171` observations cross split boundaries.
  - `600` selected images belong to those cross-split observations.
- **VERIFIED:** Cross-split observation combinations:
  - `test/train`: `67` observations
  - `train/val`: `64`
  - `test/train/val`: `30`
  - `test/val`: `10`
- **VERIFIED:** Cross-split observations by class:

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

- **VERIFIED:** `D-003` at `ml/specs/seagrass-ml-improvement/reports/DECISIONS.md:42-52` remains OPEN and says a group-aware split must be a separate approved experiment, not a silent baseline change.
- **VERIFIED:** Existing reports consistently state that near-duplicate/leakage risk may make absolute scores optimistic; no split change was made.

## 10. Feasibility of 70/15/15 grouped partitioning

- **VERIFIED:** Observation-grouped `70/15/15` partitioning is feasible with the current selected pool: `1034` groups can be allocated approximately `724/155/155`.
- **VERIFIED:** All eight classes have enough groups to appear in every partition; no class must be excluded for feasibility.
- **VERIFIED:** Exact image-level `70/15/15` is not guaranteed under group allocation because groups are variable-sized.
- **VERIFIED:** If group-complete rebuild is chosen instead of reusing the `1632` selected rows, counts and class proportions will change. That option is scientifically cleaner but requires a new approved selection manifest.
- **VERIFIED:** `halophila_minor` remains the limiting class. With `15` groups, it can support group allocation but cannot support fine-grained balancing.
- **RECOMMENDED:** Define acceptance against group proportions and per-class representation, not exact image-count equality.

## 11. Comparison of grouped-splitting methods

| Method | Available here | Strict group separation | Class stratification | 70/15/15 fit | Small-class handling | Recommendation |
|---|---|---|---|---|---|---|
| Existing image-level `train_test_split` | Yes | No | Yes | Direct | Existing baseline | Not acceptable for leakage-resistant evaluation |
| `GroupShuffleSplit` | Yes (`sklearn 1.9.1`) | Yes | No | Direct | Can omit small classes from val/test | Do not use alone |
| `GroupKFold` | Yes (`sklearn 1.9.1`) | Yes | No | Fixed k-fold, not 70/15/15 | Can omit small classes from folds | Do not use alone |
| `StratifiedGroupKFold` | Yes (`sklearn 1.9.1`) | Yes | Yes, approximate on samples | Indirect; fixed k-fold boundaries | Better, but group sizes still skew | Use as comparator/check, not direct producer |
| `iterative-stratification` package | No (`iterstrat_installed=False`) | N/A | N/A | N/A | N/A | Do not depend on it |
| Deterministic class-stratified custom group allocation | Can be implemented in a new module | Yes | Yes, at group level | Direct | Explicit quotas and no silent exclusion | Recommended |
| Repeated group partitioning | Would require custom repetition | Yes | Possible | Not needed for one official grouped test | Useful for variance studies only | Later, not for the frozen grouped test |

- **VERIFIED:** `sklearn 1.9.1` is installed and exposes `StratifiedGroupKFold`, `GroupShuffleSplit`, and `GroupKFold`.
- **VERIFIED:** No grouped splitter exists in the current repository; grep found no `StratifiedGroupKFold`, `GroupKFold`, or `GroupShuffleSplit` usage.
- **RECOMMENDED:** Primary method: deterministic custom group allocation. Justification: it directly targets `70/15/15`, keeps groups atomic, can stratify at group level, can preserve all classes, and can record every exclusion decision explicitly. `StratifiedGroupKFold` should be used as an independent reasonableness check because it is available but does not directly produce the desired split ratio.

## 12. Recommended split methodology and justification

- **RECOMMENDED:** Define the atomic split unit as the connected component of:
  1. observation ID from filename/metadata; and
  2. approved dHash near-duplicate relation from a report-only audit.
- **RECOMMENDED:** Do not use the current image-level `split_labels()` as the grouped implementation. Keep it frozen.
- **RECOMMENDED:** Use a seeded deterministic allocator:
  - seed: `42` in a new grouped-protocol config, not by mutating `SPLIT_SEED`;
  - class strata: group label for single-label observations; for any cross-label dHash union, record all labels and use a deterministic rule such as majority label with slug-order tie-break;
  - sort by class slug and group size descending for determinism;
  - shuffle within each class with the seeded RNG;
  - assign whole groups to train/val/test to approach target group quotas;
  - never split a group to satisfy an image-count target.
- **RECOMMENDED:** Preserve all groups. If QC, duplicate, or cap rules exclude a whole group or part of a group, record it in provenance rather than silently omitting it.
- **RECOMMENDED:** Resolve the selection-pool question first:
  - Option A: reuse the frozen `1632` selected rows and document `139` cap-partial, `47` QC-partial, and `3` duplicate-partial observations.
  - Option B: rebuild a group-complete candidate pool so no selected observation has excluded siblings. This changes dataset counts and requires approval.
- **RECOMMENDED:** Option B is the stronger leakage-resistant protocol; Option A is the lower-disruption comparison candidate. This audit does not choose between them.
- **RECOMMENDED:** Use dHash threshold `8` only as an additional grouping constraint if the owner approves that threshold; otherwise document the unresolved cross-observation near-duplicate pairs.

## 13. Proposed evaluation protocol

- **PROTOCOL ID:** `GROUPED-OBS-2026-11-20` (proposed; not applied).
- **Step 1 — Freeze inputs:** Record the source manifest hash `6c073420...`, split fingerprint `54502bc7...`, metadata file hashes, dHash report hash, and group-key rule.
- **Step 2 — Resolve candidate pool:** Choose Option A or Option B from section 12 before creating any manifest.
- **Step 3 — Build atomic groups:** Parse observation IDs from filenames, verify against metadata, union with approved dHash components, and record group IDs, sizes, labels, and any cross-label unions.
- **Step 4 — Allocate groups:** Use deterministic class-stratified allocation with seed `42` and target group proportions `70/15/15`.
- **Step 5 — Assess class distribution:** Report per-class image counts, group counts, one-image/multi-image groups, and train/val/test proportions. Accept imbalance only if documented.
- **Step 6 — Duplicate checks:** Require zero exact-byte duplicates across splits. Require dHash group containment within one split or an explicit documented exception.
- **Step 7 — Augmentation:** Apply augmentation only to the grouped training partition. Do not augment validation or test. Do not change the existing augmentation recipe without a separate decision.
- **Step 8 — Reproducibility:** Rebuild the grouped manifest twice; compare group manifest hash, split fingerprint, counts, group membership, and per-file split assignment.
- **Step 9 — Integrity tests:** Verify every group is in exactly one split, every selected image has a group ID, all eight classes are present, no observation crosses splits, and no file appears in two splits.
- **Step 10 — Test protection:** Create a new grouped test identity, e.g. `grouped-test-2026-11-20`. Do not reuse, overwrite, load, score, or rename the original image-level official test partition. Do not call `run_official --run`.
- **Step 11 — Provenance:** Store a new grouped manifest, hashes, checks, provenance, and report under a new candidate directory. Include `official_manifest_sha256`, `official_split_fingerprint`, and `official_test_untouched: true`.
- **Step 12 — Future experiments:** Only after approval, new experiments should reference the grouped manifest and report results as grouped-split candidate evidence. Existing Phase 1–7 results remain separate and unchanged.
- **RECOMMENDED:** No retake threshold should be reused from the image-level protocol without refitting on the grouped validation partition or documenting why it remains valid.

## 14. Required pipeline changes, including exact file paths

### 14.1 Files that should remain untouched

- `D:\pepot\marinesee\ml\src\split.py`
- `D:\pepot\marinesee\ml\src\dataset_contract.py`
- `D:\pepot\marinesee\ml\src\preprocess.py`
- `D:\pepot\marinesee\ml\src\select_frames.py`
- `D:\pepot\marinesee\ml\src\augment.py`
- `D:\pepot\marinesee\ml\src\features.py`
- `D:\pepot\marinesee\ml\src\train_svm.py`
- `D:\pepot\marinesee\ml\src\tune_svm.py`
- `D:\pepot\marinesee\ml\src\train_curated.py`
- `D:\pepot\marinesee\ml\src\identify.py`
- `D:\pepot\marinesee\ml\src\serve_identify.py`
- `D:\pepot\marinesee\ml\artifacts\candidates\phase-01\split_manifest.json`
- `D:\pepot\marinesee\ml\artifacts\candidates\phase-01\near_duplicate_audit_thr8.json`
- `D:\pepot\marinesee\ml\artifacts\candidates\phase-06\official_test\**`
- `D:\pepot\marinesee\ml\artifacts\v1\**`
- `D:\pepot\marinesee\ml\artifacts\v2\**`
- `D:\pepot\marinesee\ml\artifacts\v3\**`
- All phase `config.py` files that pin the image-level manifest hash/fingerprint.

### 14.2 Existing files relevant to compatibility

- `D:\pepot\marinesee\ml\src\split.py:10-30` — current image-level split; reference only.
- `D:\pepot\marinesee\ml\src\select_frames.py:33-48` — exact duplicate removal; reuse behavior conceptually.
- `D:\pepot\marinesee\ml\src\preprocess.py:56-74` — `cap_per_class()`; cap currently operates on files and can split observations.
- `D:\pepot\marinesee\ml\src\preprocess.py:77-99` — `list_labeled_images()`; defines the frozen listing order/variant behavior.
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\common\manifest.py:40-223` — Phase 1 manifest builder; reuse pattern, do not edit.
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\common\hashing.py` — canonical hash helpers; reuse.
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\common\phase1_checks.py:32-103` — determinism/split/duplicate check patterns; reuse pattern, do not edit.
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\common\near_duplicate_audit.py:25-146` — dHash audit; keep report-only.
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\baseline\protection.py:16-40` — protected-file list; grouped outputs must not appear there.
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\imbalance\binding.py:45-126` — image-level split replay; must not be reused for grouped order.
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\evaluation\test_eval.py:1-272` — one-shot official test evaluator; must not be called for grouped evaluation.
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\evaluation\run_official.py:20-59` — official CLI; do not rerun `--run`.
- `D:\pepot\marinesee\ml\specs\seagrass-ml-improvement\reports\DECISIONS.md:42-52` — `D-003`; needs a new approval decision before implementation.
- `D:\pepot\marinesee\docs\09-ml-pipeline.md` — SVM-only study contract; update only with a pointer after approval.
- `D:\pepot\marinesee\data\README.md` — dataset source/no-images-in-git rule; grouped manifests must remain metadata-only.

### 14.3 New files recommended only after approval

- `D:\pepot\marinesee\ml\experiments\seagrass_ml\grouping\config.py`
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\grouping\groups.py`
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\grouping\manifest.py`
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\grouping\checks.py`
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\grouping\provenance.py`
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\grouping\schemas\group_manifest.schema.json`
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\grouping\schemas\group_provenance.schema.json`
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\grouping\run_group_split.py`
- `D:\pepot\marinesee\ml\experiments\seagrass_ml\grouping\test_group_split.py`
- New artifacts under `D:\pepot\marinesee\ml\artifacts\candidates\grouped-split\` or a similarly new `phase-08-observation-grouped\` directory.

## 15. Proposed validation and acceptance checks

- **AC-G-01 — Input frozen:** Source manifest canonical hash equals `6c073420...`; split fingerprint equals `54502bc7...`; original official test artifacts unchanged.
- **AC-G-02 — Group key coverage:** Every selected/group-complete row has a non-empty observation ID; filename and metadata agree.
- **AC-G-03 — Strict group separation:** No observation or dHash-union group appears in more than one partition.
- **AC-G-04 — File uniqueness:** No file path or file SHA-256 appears in more than one partition.
- **AC-G-05 — Class coverage:** All eight trainable classes appear in train, validation, and test at the group level. If a class cannot appear in all partitions, stop and document; do not silently drop it.
- **AC-G-06 — Proportion report:** Report both group-count and image-count proportions. Aim for `70/15/15` groups; tolerance must be approved before implementation.
- **AC-G-07 — Small-class handling:** `halophila_minor` groups are explicitly listed by partition, with exact group sizes.
- **AC-G-08 — Duplicate containment:** Zero exact-byte duplicates across splits; dHash groups at approved threshold are contained in one split or explicitly documented.
- **AC-G-09 — No silent exclusion:** All QC, duplicate, capped, and excluded-group decisions are recorded with counts and reasons.
- **AC-G-10 — Determinism:** Two independent rebuilds produce identical group manifest hash, split fingerprint, group membership, counts, and per-file assignments.
- **AC-G-11 — Augmentation boundary:** Augmentation is applied only to train; validation and test rows are never passed to augmentation.
- **AC-G-12 — Official test untouched:** `runs_completed` remains `1`; no `run_official --run`; no official test image loaded or scored.
- **AC-G-13 — Feature/serve contract:** If no model is trained, runtime remains unchanged. If a model is trained later, preprocessing/features remain v3/156 and artifacts are written to a new directory only.
- **AC-G-14 — Provenance:** New grouped artifacts include source commit, data root, source manifest hash, source split fingerprint, group rule, seed, protocol ID, dHash report hash, and `official_test_untouched: true`.
- **UNVERIFIED:** These checks are proposed; none were executed because no split was generated.

## 16. Known limitations and unresolved questions

- **UNVERIFIED:** Owner approval of the grouped protocol is required before implementation.
- **UNVERIFIED:** Selection-pool Option A versus Option B from section 12 is unresolved.
- **UNVERIFIED:** dHash threshold choice is unresolved. Threshold `8` has evidence, but thresholds above `8` were not audited.
- **UNVERIFIED:** How to treat cross-observation dHash unions with different labels requires approval. Unioning prevents leakage but creates a multi-label atomic group.
- **UNVERIFIED:** No visual QA was performed; folder-label correctness is not independently verified.
- **UNVERIFIED:** Formal unit tests were not run.
- **UNVERIFIED:** Group-level test variance cannot be estimated from one test partition; repeated grouped evaluation would require a separate protocol.
- **UNVERIFIED:** The full Drive dataset is not represented; `D-004` remains open and the local root subset is not claimed to generalize to Drive totals.
- **VERIFIED:** The original official test result remains raw accuracy `0.493877551`, raw macro F1 `0.4056895666`, accepted accuracy `0.6000`, coverage `0.5918367347`, and 85% target UNMET. This report does not replace or reinterpret it.
- **VERIFIED:** `D-003` remains OPEN. This audit does not mark it resolved.

## 17. Recommended next step

- **RECOMMENDED:** Review this report and record a new decision approving a grouped-split experiment. The decision should explicitly answer:
  1. Reuse the frozen `1632` selected rows (Option A) or rebuild a group-complete candidate pool (Option B).
  2. Whether dHash threshold `8` is approved as a secondary grouping constraint.
  3. The exact deterministic allocation algorithm and tolerance for group/image proportions.
  4. The new grouped test partition ID and statement that the original official test remains untouched.
- **RECOMMENDED:** After approval, implement only the new `grouping/` namespace and new candidate artifact directory described in section 14.3.
- **RECOMMENDED:** Do not implement the split, train, or evaluate until those approvals are recorded in `DECISIONS.md` and the protocol is updated.

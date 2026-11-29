# MarineSee ML Handover (Git inspection, read-only)

## Latest nine-species readiness

**BLOCKED as of 21 November 2026.** The consolidated manifest contains 2,934 photo records, with 20 label-cleared photos in 20 independent groups. Eleven clearances came from AI-assisted visual review. Six species now have three groups. The remaining shortages are three groups each for *Halophila minor* and *Halodule pinifolia*, and one for *Halodule uninervis*. A review of 24 SeagrassSpotter *H. minor* photos yielded leads for sharper original photos and specimen IDs. See the [readiness report](NINE_SPECIES_BENCHMARK_READINESS.md) for the source checks, protected-test exclusions, and rebuild commands. [Local manifest](../data/raw/nine-species-manifest.json)

## Current handoff — observation-grouped evaluation

The first milestone is implemented and verified. The metadata-backed draft ledger lives in `ml/experiments/seagrass_ml/grouping/`. From the repo root, run `python -B -m ml.experiments.seagrass_ml.grouping --out selection-ledger.json` with a new output path. The builder uses the standard library and reads the frozen manifest, local metadata, and the stored dHash report. Its historical exposure fields reflect the Phase 1 manifest partitions. The historical manifest has 2,175 rows. Its 1,632 selected images span 1,034 observations, with 171 observations and 600 images affected by cross-partition overlap. Reconstructing the cap-free pool from the recorded eligibility decisions yields 2,058 images across 1,230 observations. This is a reference pool pending review of eligibility, duplicates, and historical exposure. The smallest class, *Halophila minor*, has 23 images in 15 observations.

The Phase 6 official test ran once on 245 images across 229 observation IDs. Keep its images and artifacts frozen. The dHash-8 audit covered the historical selections only. A visual check found that the non-test Enhalus pair `305510651_1` / `388635752_2` shows two different photographs. The cross-label pair `330846955_1` / `19727455_2` remains unresolved because it includes a protected test image. Cross-label exact duplicates and test eligibility for historically exposed observations still require review.

Two independent local builds emitted byte-identical JSON. The canonical ledger SHA-256 is `ebc457bd1e2570a1e438dc111b45d1f1e741ae99eccd1c8c6d53322a8a71d29a`. Six integrity tests passed with Python 3.13, covering selection completeness, input ordering, metadata errors, duplicate paths, count mismatches, and manifest drift.

Review [proposed decision D-021](../ml/specs/seagrass-ml-improvement/reports/DECISIONS.md#d-021--grouped-evaluation-duplicate-and-exposure-policy) before finalizing the eligible pool. Only two classes have eligible observations absent from the historical Phase 1 selection. Review the allocation specification separately before generating partitions.


Start with the [feasibility audit](GROUPED_SPLIT_FEASIBILITY_AUDIT.md), the [methodology proposal](GROUPED_EVALUATION_METHODOLOGY_PROPOSAL.md), and [decisions D-003, D-004, and D-018](../ml/specs/seagrass-ml-improvement/reports/DECISIONS.md). The proposal requires research approval before final pool selection, grouped allocation, test freeze, training, or evaluation.

### Ninth-species source audit — 21 Nov 2026

[Study objective 1](../docs/01-purpose-and-objectives.md#specific-objectives) calls for identification across all nine species. The historical SVM and its evaluation cover eight. Treat nine species as the target for the next protocol.

Checked current iNaturalist metadata by exact observation and photo ID for the two local Thalassia variants. The API returned all 458 requested observations across both variants. In the `all` folder, 720 of 743 photos still have the target source taxon and 258 have a current Research Grade observation. After requiring both and excluding the two known historical cross-label hash conflicts, 26 photos from 14 observations have CC0 or CC BY. The candidate pool becomes 190 photos across 123 observations if CC BY-NC is eligible for the intended use. These counts are from the `all` variant only. All 190 decoded and passed the existing 64px minimum-side threshold in a basic local check. Expert verification of photo content is pending.

Full image QC completed on the 190 source-screened candidates using MarineSee's existing `qc_path` with Pillow 12.2.0, NumPy 2.4.4, and scikit-image 0.26.0. Of these, 182 photos across 119 observations passed and eight received the habitat exclusion. All 26 CC0/CC BY photos across 14 observations passed. The local review CSV at `%TEMP%/marinesee-thalassia-photo-review.csv` records exact source photo IDs, licenses, attribution, QC results, and pending reviewer dispositions. An expert still needs to check the visible plant in each retained photo. The owner approved CC BY-NC for noncommercial thesis use with attribution. See [D-022](../ml/specs/seagrass-ml-improvement/reports/DECISIONS.md#d-022--ninth-species-photo-eligibility).

Thumbnail triage completed for all 182 QC-passing photos across ten local contact sheets. Fifteen photos were flagged for priority review because the target was difficult to see, the frame was predominantly habitat, or another subject dominated. These are review flags, and all 182 still await a species-level disposition. Review files are in `%TEMP%/marinesee-thalassia-visual-triage.csv` and `%TEMP%/marinesee-thalassia-contact-sheets/`.

One conflict matches a protected historical test file by its stored hash. Keep both conflicting Thalassia photos out of the new candidate pool pending review. Source taxon and Research Grade provide evidence of community identification. The diagnostic plant must still be visible and correctly labeled in the individual photograph. Complete the photo-level species review before changing the training class list. Reassess support, duplicate links, and held-out exposure across all nine classes before allocation. The historical eight-class test and models remain separate.


### Nine-species draft and support check

[Nine-species dataset validation](NINE_SPECIES_DATASET_VALIDATION.md) independently verifies draft support and recommends deferring grouped allocation pending photo-level review, license clearance, and approval of duplicate and exposure dispositions.

The draft now has 2,225 eligible images from 1,342 iNaturalist observations across nine species. It adds 167 community-identified Thalassia photos from 112 observations with source and attribution data. The builder rehashed those photos and found zero exact-byte collisions within the additions or against historical manifest hashes. Conservative grouping over historical exact-byte links yields 1,340 distinct components. Per-species component counts, in study order, are available in the ledger. The smallest class is Halophila minor with 23 photos from 15 observations. Six classes still have zero components without recorded Phase 1 exposure. Earlier exposure and additional near-duplicate links remain unverified.

Two builds matched byte for byte. Canonical ledger SHA-256 is `4617564c99e84b648af16a9185ec88ac6188a8fbf68af81fb2b8cf9fada291cf`. The output is `%TEMP%/marinesee-nine-species-ledger.json`. Rebuild from the existing eight-species ledger and triage CSV using `python -B -m ml.experiments.seagrass_ml.grouping.nine_species --base <eight-class-ledger> --review <triage-csv> --out <new-output-path>`. These counts screen feasibility only. Approval of duplicate dispositions and the evaluation population is still needed before allocation. No split or model changes were made.


## 1. Git status
- **Branch:** `main` tracking `origin/main` (`main...origin/main [ahead 1]`, per `git status -sb`).
- **HEAD:** `3779ee7` (2026-11-19 06:14:48 +0800, `reagan13`) — “Package the approved SVM as v3 and record Phase 7 validation.”
- **Recent relevant commits:** `4189a49` (3D/model evidence), `81fd158` (track locked SVM), `ed56593`, `ad87142` (working app/identify/checklist), `3e975e7` (first).
- **Staged:** none.
- **Unstaged (modified):** `app/pubspec.lock` (dependency/SDK-constraint downgrades vs HEAD; see `git diff -- app/pubspec.lock`, e.g. `dart >=3.10.8`/`flutter >=3.38.0` vs prior `>=3.13/3.47`, package version reductions).
- **Untracked:** `app/assets/models-3d/thalassia_hemprichii_lesson.old-picture.mp4` (~8.3 MB, present in `app/assets/models-3d/`), `docs/23-handoff-context.md`.
- **Deleted/added (working tree):** none beyond above. The large Phase 1–7 implementation/docs/artifact set is already contained in local commit `3779ee7` (not pushed).

## 2. Implementation changes (verified by code/artifacts/reports)
| Phase | Implemented (code + experiment outputs) | Docs/reports only or tested-only notes |
|---|---|---|
| 1 Baseline/reproducibility | `ml/experiments/seagrass_ml/baseline/`, `ml/experiments/seagrass_ml/common/` (manifest/hash/consistency/schemas/checks). Outputs: `ml/artifacts/candidates/phase-01/*` (`split_manifest.json`, hashes, `baseline_comparison.json` all-pass, reproduction/provenance/run records, checks, smoke/near-duplicate audits). | `ml/specs/.../reports/PHASE_1_BASELINE.md`, phase spec/tasks committed. Test accessed once under D-010 as evidence-only (recorded in comparison/log). |
| 2 Imbalance | `ml/experiments/seagrass_ml/imbalance/`. Outputs: `ml/artifacts/candidates/phase-02/` conditions `C1..C5`, comparison/checks/handoff/report/run summary. | `PHASE_2_IMBALANCE.md`, experiment log rows. **No material improvement** recorded (winner/control retained). |
| 3 Augmentation | `ml/experiments/seagrass_ml/augmentation/`. Outputs: `ml/artifacts/candidates/phase-03/` `A1..A6` with copy plans/metrics, comparison/checks/handoff (`run.stdout.log` included). | `PHASE_3_AUGMENTATION.md`, log rows. **No improvement**; `A2_current` retained. |
| 4 Feature engineering | `ml/experiments/seagrass_ml/features/`. Outputs: `ml/artifacts/candidates/phase-04/` `F0..F11` (per-candidate feature specs/metrics), comparison/checks/handoff/control reproduction. | `reports/PHASE_4_FEATURE_ENGINEERING.md`, log. **No improvement**; `F0_v3_control` retained. |
| 5 SVM optimization | `ml/experiments/seagrass_ml/svm/`. Outputs: `ml/artifacts/candidates/phase-05/` full search (65 conditions), `search_space.json`/`search_results.json`, winner bundle, comparison/checks/handoff. | `reports/PHASE_5_SVM_OPTIMIZATION.md`, log. **No improvement**; control/tie-break winner retained. |
| 6 Evaluation & model selection | `ml/experiments/seagrass_ml/evaluation/`. Outputs: `ml/artifacts/candidates/phase-06/` (`selection.json`, frozen config/dir, `validation_metrics.json`, `official_test/{official_metrics.json,test_predictions.json,test_confusion_matrix.json,feature_parity.json,official_test_checks.json,test_access.json,...}`). | `reports/PHASE_6_SELECTION.md`, log/decisions. Selection validation-based; official test scored **exactly once** (D-018). 85% unmet. |
| 7 Packaging & integration | `ml/experiments/seagrass_ml/integration/`. Outputs: `ml/artifacts/v3/` (tracked JSON/manifest/checks/metrics/provenance/run_summary/threshold/feature_spec/label_map + on-disk `svm_seagrass_v3.joblib`), `reports/PHASE_7_INTEGRATION.md`, `ml/specs/.../reports/FINAL_REPORT.md`. | Integration “submitted” as **REVIEW_REQUIRED** (not a claim of approval). Contract/load checks recorded; no retune/rerun. |

**Committed vs working tree:** phase implementations/outputs above are in `3779ee7`. Nothing in current unstaged/untracked files implements new ML phases.

## 3. Dataset and augmentation (actual pipeline, from code/artifacts)
- **Location/classes (source of truth in artifacts):** data root `D:\pepot\marinesee\assets\species\Seagrass` (`ml/artifacts/v2/metrics.json`, phase-01/v3 provenance). Trainable 8 classes = `TRAINABLE_SPECIES` (`ml/src/dataset_contract.py`: all study species except held-out `thalassia_hemprichii`); `TRAIN_VARIANT="all"`; 9 study species defined but Thalassia held out pending audit.
- **Counts/selection:** listed **2175**, kept **2058**, skipped **117** (`habitat` 106, `duplicate` 11), per-class cap **400** (`MAX_PER_CLASS` in `ml/src/train_curated.py`) → **1632** after cap (`ml/artifacts/v2/metrics.json`, phase-01 `baseline_comparison.json` reproduced identically). Dedup = exact-duplicate removal reported in selection/metrics (`duplicates_dropped: 11`); leaf/habitat filtering via selection step (`select_leaf_frames` in `train_curated.py`).
- **Split:** stratified 70/15/15, seed **42** (`ml/src/dataset_contract.py` `SPLIT_SEED=42`, `SPLIT_RATIOS`; `ml/src/split.py`). Real train **1142**, augmented train **1667** (+525 copies), val **245**, test **245**. Frozen manifest SHA-256 `6c073420…` (phase-01/v3 provenance).
- **Augmentation (train-only):** `ml/src/augment.py` `AUGMENT_SPEC` — `copies_per_photo=3`, kinds `[hflip, rot15, rot-15, rot25, rot-25, scale85, scale115, bright-12, bright+12]`, rotation `[15,25]°`, scale `[0.85,1.15]`, brightness `0.12`, hue unchanged; stop = median real-train count of classes above overall median, capped at **200**. Applied only to training in pipeline (`augment_train` on train in `train_curated.py`; phase records state train-only/0 test loaded).
- **Discrepancies/limits (verified/reported):** local subset differs from Drive counts (e.g. `halodule_pinifolia` listed 85 in v2 metrics; docs note Drive larger — not re-audited here). Near-duplicate cross-split risk remains open (D-003; phase-01 notes threshold-8 audit found groups). Phase-3 targeted condition hit per-photo copy caps for some weak classes (recorded in experiment log).

## 4. Model and evaluation
- **Current runtime/default:** v2 remains default (D-020). `ml/artifacts/v2/` JSON/metrics tracked; `ml/artifacts/v2/svm_seagrass_v2.joblib` exists locally but is **gitignored/untracked**. Integration check recorded `health_default_v2: svm_v2`; `ml/artifacts/README.md`/`docs/09-ml-pipeline.md` updated in `3779ee7`.
- **Frozen research/config:** selected `P5-S0_control_rbf_C100_g0.01_none` (`phase-06/selection.json`, freeze SHA `46118765…`). Pipeline `StandardScaler` + `SVC`, RBF, `C=100`, `gamma=0.01`, `probability=True`, final `class_weight=None` (per selection/frozen config/v3 metrics). Feature **v3**, length **156**, image **256x256**. Retake threshold **0.44** fit on validation only (rule: best accepted accuracy with coverage ≥ 0.50).
- **Metrics (verified):** val acc **0.538776**, val macro F1 **0.474437**. Official held-out test (once, `phase-06/official_test/official_metrics.json`): raw acc **0.493878**, macro F1 **0.405690**, weighted F1 **0.490049**; accepted acc **0.6000** @ **0.591837** coverage (145/245). 85% target **UNMET** (raw/accepted). v2 baseline metrics identical on these key values (`ml/artifacts/v2/metrics.json`, phase-01 comparison).
- **Selection procedure:** Phases 2–5 compared on validation with locked test; phase winners tied on val macro F1 → Phase 6 tie-break froze control config (D-017), then scored official test exactly once (D-018), no post-test tuning (`official_test_checks`/summary).
- **v3 identity:** **packaging copy, not newly trained**. `ml/artifacts/v3/provenance.json`: source freeze/commit `4189a49…`, packaged in `3779ee7` context; `checks.json` `model_bytes_exact`/`source_freeze_matches` pass; v3 joblib on disk (2,090,601 B) same size as local v2 joblib. `v3` artifact JSONs tracked, but `ml/artifacts/v3/svm_seagrass_v3.joblib` is **gitignored and not tracked** (only v1 joblib excepted in `.gitignore`).

## 5. Integration and validation
- **Phase 7 status:** `REVIEW_REQUIRED` (`reports/PHASE_7_INTEGRATION.md`, `FINAL_REPORT.md`, v3 `run_summary.json` status COMPLETE/submitted context).
- **Checks (actual):** `ml/artifacts/v3/checks.json` → **27/27 PASS**, `all_pass: true` (artifact presence/hashes incl. model SHA `a38aa578…`, freeze match, feature spec/length 156, label map 8 classes, clean-process load, feature/model input length, probability sum, API identify status/contract/keys/slug/conf/threshold, `health_default_v2`, error empty/oversize/unreadable, app parser contract `api_classifier.dart`, baseline v1/v2 hashes unchanged, `official_test_not_rerun: 1`).
- **Runtime/app behavior:** no intended runtime/default or API-contract change; v2 remains default, parser unchanged per checks. No app source changes in `3779ee7`; only `app/pubspec.lock` is locally modified now (uncommitted).
- **Unresolved/warnings:** 85% unmet; v3 joblib missing from git (special handling needed if repo must carry it); D-003/D-004/D-005/D-006/D-007/D-008 and small-support/overfitting/held-out 8-class limits remain open per reports/docs; pubspec downgrade unexplained.

## 6. Commit assessment (current working tree)
| Category | Files | Reason |
|---|---|---|
| **A. Ready to commit** | *(none as-is)* | No staged changes; remaining edits are either unrelated drift, context-only, or require intent confirmation. |
| **B. Requires review or verification** | `app/pubspec.lock` | Unstaged downgrade of Dart/Flutter/package constraints vs HEAD; verify it matches the intended toolchain/environment before including (or revert/regenerate deliberately). |
| | `docs/23-handoff-context.md` | Untracked handoff snapshot (useful) but overlaps `docs/22-project-status-report.md`; confirm it should live in repo and is accurate before adding. |
| **C. Should remain uncommitted or excluded** | `app/assets/models-3d/thalassia_hemprichii_lesson.old-picture.mp4` | Untracked large “old-picture” asset duplicate; exclude unless explicitly intended to replace/ship (and note app asset refs/size). |
| **D. Generated artifacts requiring special handling** | `ml/artifacts/v3/svm_seagrass_v3.joblib` (exists on disk, **not tracked**) | Required by v3 package/provenance but blocked by `.gitignore` (`ml/artifacts/**/*.joblib`, only v1 exempt). Decide: keep external/LFS/exception+commit, or accept metadata-only v3 in git (current state). |
| | `ml/artifacts/v2/svm_seagrass_v2.joblib` (local, gitignored) | Runtime/default model file not in git (known D-005 context); handle via documented recovery/distribution, not accidental commit. |
| | `ml/artifacts/candidates/**/features_cache.npz` (tracked in `3779ee7`) | Large generated caches already committed; no new action now, but note for future history/size policy (already part of ahead commit). |

*Note:* `3779ee7` (ahead of origin) already commits the seven-phase code/specs/reports/candidate outputs and v3 metadata; “ready to commit” for that body depends on review/push of that commit, not on new working-tree ML changes.

## 7. Final summary
- **Overall status:** Phase 1–7 work is **implemented and recorded** in local commit `3779ee7` with validation evidence; Phase 7 is **REVIEW_REQUIRED** (27/27 integration checks passed, v2 default unchanged). Official held-out test: **49.39% acc / 0.406 macro F1** (accepted 60.00% @ 59.18% coverage, thr 0.44) — **85% unmet**. v3 is a **packaged copy** of the frozen Phase 6 model (no new training), but its `.joblib` is not git-tracked.
- **Important unresolved issues:** 8-class (Thalassia held out), local-vs-Drive subset, near-duplicate leakage risk (D-003), overfitting/small supports (e.g. *H. minor*), v2/v3 joblib distribution vs gitignore, pubspec lock drift, and open doc/threshold/label-map conflicts noted in project decisions.
- **Recommended commit grouping (if proceeding):**
  1. **Review/push existing ML commit as-is (preferred starting point):** `3779ee7` (after independent review) — no file changes required now.  
  2. **Separate (only if verified):** `app/pubspec.lock` alone, with note on toolchain intent.  
  3. **Separate (optional, after accuracy review):** `docs/23-handoff-context.md`.  
  4. **Do not include:** old 3D mp4. Handle v3/v2 joblibs via explicit artifact policy (gitignore exception/LFS/release asset), not mixed into code commits.
- **Exact checks/commands before committing anything further (or before push):**
  - `git status --porcelain=v1 -b` and `git show --name-status --oneline -1` (confirm scope).
  - `git diff -- app/pubspec.lock` (decide keep/revert) and `flutter pub get` / build sanity on the intended Flutter/Dart SDK **on a physical-device workflow** if lock is changed (verification needed; not run here).
  - Confirm artifact policy: `git check-ignore -v ml/artifacts/v3/svm_seagrass_v3.joblib` and verify on-disk hashes match `ml/artifacts/v3/checks.json` / `artifact_manifest.json`.
  - (Optional re-verification, no mutation expected) `.venv\Scripts\python.exe -m ml.experiments.seagrass_ml.integration.run_phase7` — confirms packaging/checks; **do not** rerun official test (`run_official --run` forbidden by D-018).
  - Inspect untracked media intent: `Get-Item app/assets/models-3d/thalassia_hemprichii_lesson.old-picture.mp4`.

*No files were modified, staged, committed, or pushed during this inspection; runtime/default model not altered.*  
*(Report saved at the path below at user request.)*

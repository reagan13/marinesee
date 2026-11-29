# Decision Log

**Status:** Open items await human/orchestrator approval.  
**Rule:** A decision is not real until it is recorded here with an owner, date,
and consequence. Code must not silently resolve a conflict.

## D-000 — Specification package approval and Phase 1 authorization

- **Type:** IMPLEMENTATION
- **Date:** 18 Nov 2026
- **Owner:** Human project owner
- **Decision:** Approve the specification package and authorize Phase 1
  (Baseline and Reproducibility) only. Phases 2–7 remain unauthorized until
  their gates are reached.
- **Consequence:** Agent 1 may execute the Phase 1 task list. No shared ML
  contract, baseline artifact, app file, or production model may be changed.
- **Status:** ACCEPTED

## D-001 — Nine study species vs eight trainable classes

- **Type:** CONFLICT
- **Evidence:** `docs/11-species.md`; `ml/src/dataset_contract.py:21-30`;
  `ml/artifacts/inventory.md`.
- **Current repo default:** nine study species; eight trainable; Thalassia held out.
- **Proposed decision:** keep the eight-class training scope for this initiative.
  Do not delete the ninth species from the study or app. Add Thalassia only after
  a mix-in audit and an approved decision.
- **Consequence:** all results are eight-class results and must be labeled as such.
- **Status:** OPEN — proposed default, no change.

## D-002 — Baseline source of truth

- **Type:** IMPLEMENTATION
- **Evidence:** curated run `20261106T172238348Z-svm` vs locked v1
  `20261014T120604669Z-svm`.
- **Proposed decision:** use the curated run (RBF `C=100`, `gamma=0.01`, v3,
  test 49.4%) as the working baseline. Keep locked v1 (`C=3`, v2, test 42.1%) as
  the prior reference, not as the comparison target.
- **Consequence:** all phase deltas are measured against the curated baseline.
- **Status:** OPEN — proposed default.

## D-003 — Near-duplicate leakage and group-aware split

- **Type:** OPEN
- **Evidence:** `ml/src/select_frames.py:33-48` handles exact bytes only;
  same-plant/burst photos can cross splits.
- **Proposed decision:** Phase 1 audits near-duplicates and reports the risk. Do
  not change the split in Phase 1. A group-aware split is a separate approved
  experiment, not a silent baseline change.
- **Consequence:** if the audit finds material leakage, results may be optimistic;
  this must be stated in the final report until a group-aware split is approved.
- **Status:** OPEN.

## D-004 — Local dataset vs Drive-full dataset

- **Type:** OPEN
- **Evidence:** `ml/artifacts/inventory.md:47`; local *H. pinifolia* is 85 vs 876
  on Drive.
- **Proposed decision:** run this initiative on the local root to preserve
  comparability with the baseline. Treat the Drive-full dataset as a separate
  approved batch with its own baseline and report.
- **Consequence:** results do not generalize to the Drive total.
- **Status:** OPEN — proposed default.

## D-005 — Distribution and tracking of the v2 artifact

- **Type:** OPEN
- **Evidence:** `.gitignore:32-33`; `ml/artifacts/README.md`; v2 joblib is local.
- **Proposed decision:** keep bulky joblib files out of git; store the approved
  artifact in Drive with a SHA-256 and commit hash in provenance. Do not claim
  reproducibility from git alone until the artifact is retrievable.
- **Consequence:** the final report must name the artifact's recovery source.
- **Status:** OPEN.

## D-006 — Label map documentation conflict

- **Type:** CONFLICT
- **Evidence:** `docs/09-ml-pipeline.md:75` says `0..8`; actual v2 map is `0..7`.
- **Proposed decision:** document `0..7` for the eight-class model and reserve
  `0..8` for a future nine-class model. Update the doc only with approval.
- **Consequence:** no model behavior change; documentation accuracy improves.
- **Status:** OPEN.

## D-007 — App fallback confidence vs server threshold

- **Type:** CONFLICT
- **Evidence:** `app/lib/classify/identify_config.dart:18` uses 0.20;
  `ml/src/identify.py:84-127` and v2 metrics use 0.44.
- **Proposed decision:** no app change in this initiative. The app prefers the
  server's `low_confidence` boolean, so server-present behavior is correct.
  Document the mismatch and revisit only if the app must work without the server.
- **Consequence:** offline/no-server fallback remains 0.20 and must not be
  described as the frozen model threshold.
- **Status:** OPEN — no change.

## D-008 — Materiality threshold for promotion

- **Type:** IMPLEMENTATION
- **Proposed decision:** a candidate must beat its phase control by at least
  +0.005 absolute validation macro F1 to be proposed as a winner. A smaller
  change is "no improvement".
- **Consequence:** prevents noise from being promoted as progress.
- **Phase 2 note (2026-11-19):** used provisionally as +0.005. No treatment
  beat the control, so the no-improvement conclusion is threshold-independent.
  Status remains OPEN.
- **Phase 3 note (2026-11-19):** used provisionally as +0.005 for the
  augmentation winner. If a candidate is within noise of the threshold, state
  the dependence on D-008. Status remains OPEN.
- **Phase 4 note (2026-11-19):** used provisionally as +0.005 against the
  `F0_v3_control` feature control. If a candidate is within noise of the
  threshold, state the dependence on D-008. Status remains OPEN.
- **Status:** OPEN — proposed default.

## D-009 — "OpenCV preprocessing" vs actual PIL/skimage pipeline

- **Type:** CONFLICT
- **Evidence:** the improvement brief describes OpenCV preprocessing. The repo
  has no OpenCV dependency; `ml/requirements.txt` uses Pillow, scikit-image,
  scipy, and scikit-learn. `ml/src/preprocess.py` and `leaf_focus.py` use PIL and
  skimage.
- **Proposed decision:** treat the existing PIL/skimage implementation as the
  source of truth. Do not add OpenCV merely to match the brief.
- **Consequence:** documentation should describe the real pipeline; no rewrite is
  implied by the brief's wording.
- **Status:** OPEN — proposed default.

## D-010 — One-time Phase 1 baseline reproduction test access

- **Type:** IMPLEMENTATION
- **Date:** 18 Nov 2026
- **Owner:** Human project owner (approved via orchestrator)
- **Context:** The approved protocol locks the test split until Phase 6. Agent 1
  scored the frozen test split once during Phase 1 solely to verify the recorded
  curated baseline (`BASE-20261106`). No model, feature, augmentation, threshold,
  or split decision was based on the test score.
- **Decision:** Authorize this single Phase 1 baseline-reproduction test access.
  The resulting test metrics are evidence-only. Test remains locked for Phases
  2–5. Phase 6 scores the final selected configuration once. Every run record
  using this exception must cite `D-010` and label the test metrics
  "authorized baseline reproduction".
- **Alternatives considered:** (a) require a new Phase 1 run without test access;
  (b) discard Phase 1 and restart from a clean split. Both were rejected because
  the recorded test score was already known and no selection used it.
- **Consequences:** Phase 1 may retain the reproduced test metrics. No later
  phase may use them to choose or tune a model. Any test-guided change
  invalidates the test claim and requires a new, untouched evaluation.
- **Evidence:** `ml/artifacts/candidates/phase-01/run_record.json`
  (`test_metrics`), `reproduction_summary.json`, `reports/PHASE_1_BASELINE.md`.
- **Status:** ACCEPTED

## D-011 — Phase 2 class-imbalance authorization

- **Type:** IMPLEMENTATION
- **Date:** 19 Nov 2026
- **Owner:** Human project owner (approved via orchestrator)
- **Context:** Phase 1 is APPROVED. The owner authorized the next phase.
- **Decision:** Authorize Phase 2 (class imbalance) only. The test split remains
  locked; Phase 2 uses validation only. Phases 3–7 remain NOT_STARTED.
- **Alternatives considered:** skip Phase 2 and jump to Phase 4 features.
  Rejected because later comparisons are defined relative to the Phase 2 control.
- **Consequences:** Agent 2 may implement and run the declared conditions under
  the frozen manifest. Any shared ML change or test access needs a new decision.
- **Evidence:** `phases/phase-02-imbalance/SPEC.md`, `TASKS.md`.
- **Status:** ACCEPTED

## D-012 — Phase 2 run record omits test metrics

- **Type:** CONFLICT
- **Date:** 19 Nov 2026
- **Owner:** Orchestrator
- **Context:** The frozen Phase 1 `run_record.schema.json` and `metrics.schema.json`
  require test metrics. Phase 2 must not read the test split.
- **Decision:** Phase 2 uses a phase-scoped run-record schema that records
  `test_access: {accessed: false, decision: "locked"}` and no test metrics. The
  Phase 1 schemas remain unchanged for Phase 1 evidence.
- **Scope note (2026-11-19):** the same phase-scoped no-test-metrics pattern
  applies to Phases 3–5. Each phase owns its schema and must cite D-012; test
  remains locked.
- **Alternatives considered:** (a) placeholder test metrics; (b) relax the shared
  Phase 1 schema. Rejected because (a) is false evidence and (b) weakens the
  frozen Phase 1 contract.
- **Consequences:** Phase 2–5 artifacts must cite D-012 and use the phase-scoped
  schema. Phase 6 will score the final selected model once.
- **Evidence:** `phases/phase-02-imbalance/SPEC.md` (test split not accessed),
  `ACCEPTANCE_CRITERIA.md` AC-P2-03.
- **Status:** ACCEPTED

## D-013 — Phase 3 augmentation authorization

- **Type:** IMPLEMENTATION
- **Date:** 19 Nov 2026
- **Owner:** Human project owner (approved via orchestrator)
- **Context:** Phase 2 is APPROVED with no improvement. The owner authorized the
  next phase.
- **Decision:** Authorize Phase 3 (data augmentation) only. The test split
  remains locked; Phase 3 uses validation only. Phases 4–7 remain NOT_STARTED.
- **Alternatives considered:** skip Phase 3 and jump to Phase 4 features.
  Rejected because augmentation is the declared next factor and Phase 2 left the
  base pipeline unchanged.
- **Consequences:** Agent 3 may implement and run the six declared conditions
  under the frozen manifest. Any shared ML change or test access needs a new
  decision. Phase 3 uses the phase-scoped no-test-metrics run record per D-012.
- **Phase 3 control:** `A2_current` (current curated augmentation,
  `class_weight=None`), which reproduces Phase 2 `C1_control_none`. `A1_none`
  is the no-augmentation baseline. The +0.005 promotion threshold applies
  against `A2_current`; report deltas against both.
- **Evidence:** `phases/phase-03-augmentation/SPEC.md`, `TASKS.md`.
- **Status:** ACCEPTED

## D-014 — Phase 4 feature-engineering authorization

- **Type:** IMPLEMENTATION
- **Date:** 19 Nov 2026
- **Owner:** Human project owner (approved via orchestrator)
- **Context:** Phase 3 is APPROVED with no improvement. The owner authorized the
  next phase.
- **Decision:** Authorize Phase 4 (feature engineering) only. The test split
  remains locked; Phase 4 uses validation only. Phases 5–7 remain NOT_STARTED.
- **Alternatives considered:** skip Phase 4 and jump to Phase 5 SVM optimization.
  Rejected because the Phase 4 feature contract is a dependency for a fair SVM
  comparison and the phase spec requires declared ablations and candidates.
- **Consequences:** Agent 4 may add candidate extractors, selectors, and run
  records under `ml/experiments/seagrass_ml/features/`. Shared `ml/src/features.py`
  semantics, v2/v3, the manifest, and baseline artifacts remain unchanged. Any
  shared ML change or test access needs a new decision. Phase 4 uses the
  phase-scoped no-test-metrics run record per D-012.
- **Phase 4 control:** `F0_v3_control` — Phase 3 `A2_current` train rows,
  current v3 feature vector (156), fixed RBF SVM (`C=100`, `gamma=0.01`,
  `class_weight=None`, `probability=False`). The +0.005 promotion threshold
  applies against this control; report deltas against it.
- **Evidence:** `phases/phase-04-feature-engineering/SPEC.md`, `TASKS.md`.
- **Status:** ACCEPTED

## D-015 — Phase 4 approval and Phase 5 SVM authorization

- **Type:** IMPLEMENTATION
- **Date:** 19 Nov 2026
- **Owner:** Human project owner (approved via orchestrator)
- **Context:** Phase 4 is COMPLETE (pending review) with no feature improvement.
  No candidate beat the `F0_v3_control` by +0.005; the best alternative was
  `F7_morph_v4` at 0.464267 macro F1 (delta -0.010171). The owner approved the
  no-improvement result and authorized the next phase.
- **Decision:** Approve Phase 4 and authorize Phase 5 (SVM optimization) only.
  Phase 5 uses `F0_v3_control` / v3 features with `A2_current` augmentation as
  its control. The test split remains locked; Phase 5 uses validation only.
  Phases 6–7 remain NOT_STARTED.
- **Alternatives considered:** promote `F7_morph_v4` despite the negative delta,
  or skip Phase 5. Rejected because the feature candidate did not clear the
  materiality threshold and Phase 5 isolates kernel, regularization, and
  class-weight effects on the approved feature contract.
- **Consequences:** Agent 5 may implement and run the declared search under
  `ml/experiments/seagrass_ml/svm/`. Shared `ml/src` files, manifest, features,
  labels, and baseline artifacts remain read-only. Any shared ML change or test
  access needs a new decision. Phase 5 uses the phase-scoped no-test-metrics
  record per D-012.
- **Phase 5 control:** `S0_control_rbf_C100_g0.01_none` — v3 features,
  `A2_current` train rows (1,667), RBF `C=100`, `gamma=0.01`,
  `class_weight=None`, `probability=False`; expected validation accuracy
  `0.5387755102040817` and macro F1 `0.47443749645258915`.
- **Materiality:** +0.005 absolute validation macro F1 versus the control
  (D-008 remains OPEN, provisional).
- **Evidence:** `phases/phase-04-feature-engineering/SPEC.md`, `TASKS.md`,
  `phases/phase-05-svm-optimization/SPEC.md`, `TASKS.md`.
- **Status:** ACCEPTED

## D-016 — Phase 5 approval and Phase 6 validation authorization

- **Type:** IMPLEMENTATION
- **Date:** 19 Nov 2026
- **Owner:** Human project owner (approved via orchestrator)
- **Context:** Phase 5 is COMPLETE (pending review) with no SVM improvement.
  All `65` declared candidates were compared on validation; the control
  `S0_control_rbf_C100_g0.01_none` won at macro F1 `0.474437` and accuracy
  `0.538776`. Four configurations tied and the declared tie-break selected the
  control. No candidate cleared the +0.005 materiality threshold. The test split
  remained locked (`245` rows counted, `0` loaded).
- **Decision:** Approve Phase 5 and authorize Phase 6 (evaluation and selection)
  on validation only. The test split remains locked. Official test scoring
  requires a separate written authorization after the final configuration is
  selected, frozen, and hashed. Phase 7 remains NOT_STARTED.
- **Alternatives considered:** promote a tied non-control configuration or skip
  Phase 6. Rejected because all tied candidates are validation-equivalent and
  the control is the simplest approved configuration; Phase 6 must still compare
  the approved winners, analyze errors, and freeze one artifact before any test
  access.
- **Consequences:** Agent 6 may implement and run validation-only comparison
  under `ml/experiments/seagrass_ml/evaluation/` and write Phase 6 artifacts
  under `ml/artifacts/candidates/phase-06/`. Phase 6 must not read, load,
  featurize, or score test images, and must use the phase-scoped no-test-metrics
  record per D-012. Shared `ml/src` files, the manifest, features, labels, and
  baseline artifacts remain read-only. Any shared ML change or test access needs
  a new decision.
- **Phase 6 candidates:** approved winners
  `P2-C1_control_none`, `P3-A2_current`, `P4-F0_v3_control`, and
  `P5-S0_control_rbf_C100_g0.01_none`; these are validation-equivalent controls.
  The selected configuration must be frozen and hashed before any test request.
- **Evidence:** `phases/phase-05-svm-optimization/SPEC.md`, `TASKS.md`;
  `reports/PHASE_5_SVM_OPTIMIZATION.md`;
  `ml/artifacts/candidates/phase-05/checks.json`.
- **Status:** ACCEPTED

## D-017 — Phase 6 validation selection and freeze

- **Type:** IMPLEMENTATION
- **Date:** 19 Nov 2026
- **Owner:** Agent 6 (validation-only selection under D-016)
- **Context:** Four approved winners were compared on the same frozen validation
  manifest: `P2-C1_control_none`, `P3-A2_current`, `P4-F0_v3_control`, and
  `P5-S0_control_rbf_C100_g0.01_none`. All four are validation-equivalent
  controls: accuracy `0.538776`, macro F1 `0.474437`, train/validation gap
  `0.525563`. The test split stayed locked (`245` rows counted, `0` loaded).
- **Decision:** Select `P5-S0_control_rbf_C100_g0.01_none` using the documented
  tie-break: no changed factors, probability-enabled artifact for the
  validation-frozen threshold, then later approved phase order. Freeze the
  model, feature spec, label map, threshold, seed, and commit before any test
  access. Freeze SHA-256:
  `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4`.
- **Alternatives considered:** select a validation-equivalent earlier control or
  select a tied non-control candidate. Rejected because the earlier controls
  lack the probability-enabled threshold artifact and no candidate improved on
  validation.
- **Consequences:** Phase 6 remains IN_PROGRESS. AC-P6-01..03 are MET and
  AC-P6-07 is MET SO FAR; AC-P6-04..06 require the official test run. No test
  image may be opened, loaded, featurized, or scored until a separate written
  decision names the freeze hash and authorizes exactly one official test run.
  No model, feature, threshold, split, or label change is allowed after that
  access. Phase 7 remains NOT_STARTED.
- **Evidence:** `reports/PHASE_6_SELECTION.md`;
  `ml/artifacts/candidates/phase-06/comparison.json`,
  `frozen_config.json`, `checks.json`.
- **Status:** ACCEPTED

## D-018 — Phase 6 official test access authorization

- **Type:** IMPLEMENTATION
- **Date:** 19 Nov 2026
- **Owner:** Human project owner (approved via orchestrator)
- **Context:** Phase 6 validation selection and freeze are complete under D-017.
  The selected configuration is `P5-S0_control_rbf_C100_g0.01_none` with freeze
  SHA-256
  `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4`.
  The test split has not been read (`245` rows counted, `0` loaded).
- **Decision:** Authorize exactly one official Phase 6 test run against that
  freeze hash. The run may open the `245` frozen test images, extract the frozen
  v3 features, score the frozen model once, and report raw and accepted-photo
  metrics. The operator must record the access time, freeze hash, model hash,
  feature-pipeline parity check, and commit.
- **Prohibited:** No model, feature, threshold, split, label, preprocessing, or
  SVM change after test access. No second test run. No tuning or candidate
  reselection using test results. No test augmentation.
- **Consequences:** Executed once on 19 Nov 2026 (`2026-11-18T21:37:16Z`):
  `245` test rows loaded and scored; raw accuracy `0.493878`, raw macro F1
  `0.405690`; accepted accuracy `0.600000` at coverage `0.591837`. The 85% line
  is UNMET. The frozen configuration remains immutable; the official test record
  is separate evidence. Phase 6 is REVIEW_REQUIRED; Phase 7 remains NOT_STARTED
  until Phase 6 is approved.
- **Evidence:** `reports/PHASE_6_SELECTION.md`;
  `ml/artifacts/candidates/phase-06/frozen_config.json`;
  `ml/artifacts/candidates/phase-06/official_test/test_access.json`,
  `official_metrics.json`, `official_test_checks.json`.
- **Status:** ACCEPTED

## D-019 — Phase 6 approval and Phase 7 authorization

- **Type:** IMPLEMENTATION
- **Date:** 19 Nov 2026
- **Owner:** Human project owner (approved via orchestrator)
- **Context:** Phase 6 completed validation comparison, selection, freeze, and
  exactly one official test run under D-017/D-018. The official test used the
  frozen model and feature pipeline: `245` rows loaded and scored; raw accuracy
  `0.493878`, raw macro F1 `0.405690`; accepted accuracy `0.600000` at coverage
  `0.591837`. The 85% line is UNMET. Feature parity passed on `245` validation
  rows with max abs diff `0.0`; no post-test tuning occurred.
- **Decision:** Approve Phase 6 and authorize Phase 7 (integration) to start.
  Phase 7 must use the exact frozen Phase 6 artifact and must not retune, rerun
  the test, change the split, or change the app/API contract.
- **Alternatives considered:** reopen Phase 6, run a second test, or tune after
  seeing results. Rejected because D-018 permits exactly one test run and
  post-test tuning would invalidate the evaluation.
- **Consequences:** Phase 6 is APPROVED. Phase 7 may package the frozen artifact,
  verify load/parity, and validate the existing API and Flutter parser without
  model changes. Phase 7 remains NOT_STARTED until work begins.
- **Evidence:** `reports/PHASE_6_SELECTION.md`;
  `ml/artifacts/candidates/phase-06/official_test/official_metrics.json`,
  `official_test_checks.json`, `test_access.json`;
  `ml/artifacts/candidates/phase-06/frozen_config.json`.
- **Status:** ACCEPTED

## D-020 — Phase 7 integration start and artifact placement

- **Type:** IMPLEMENTATION
- **Date:** 19 Nov 2026
- **Owner:** Human project owner (approved via orchestrator)
- **Context:** Phase 6 is APPROVED with the frozen artifact
  `P5-S0_control_rbf_C100_g0.01_none` (freeze SHA-256
  `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4`). The
  official test is complete and must not be rerun. Phase 7 needs a placement
  decision because `ml/src/identify.py` currently prefers `ml/artifacts/v2`.
- **Decision:** Start Phase 7 and package the exact frozen model as a new
  `ml/artifacts/v3/` artifact with label map, feature spec, metrics, threshold,
  provenance, and manifest reference. Keep the default model preference at
  `v2`; do not change `ml/src/identify.py`, the API response contract, or the
  Flutter app in this pass.
- **Alternatives considered:** overwrite `v2`, change the default to `v3`, or
  edit the app/API. Rejected because Phase 6 showed no improvement over `v2`,
  and baseline artifacts/contracts must stay intact.
- **Consequences:** Phase 7 may copy the frozen joblib, generate `v3` sidecars,
  and validate the artifact in isolation and through the existing handler. Any
  default-preference change needs a separate decision. No retuning and no second
  test run.
- **Evidence:** `ml/artifacts/candidates/phase-06/frozen_config.json`;
  `ml/artifacts/candidates/phase-06/official_test/official_metrics.json`;
  `reports/PHASE_6_SELECTION.md`.
- **Status:** ACCEPTED

## D-021 — Grouped evaluation duplicate and exposure policy

- **Type:** OPEN
- **Date:** 21 Nov 2026
- **Status:** Benchmark population and exposure policy approved by the owner. Dataset remains blocked at photo-label clearance.
- **Approved scope:** All nine study species in a group-separated benchmark on the existing pool, with historical reuse disclosed. Exclude complete protected-test-linked groups and both groups in the unresolved protected pair. An independent Mati City holdout addresses a separate evaluation question. [Readiness evidence](../../../../reports/NINE_SPECIES_BENCHMARK_READINESS.md)
- **Context:** The verified draft ledger contains 2,058 eligible images across 1,230 observations. Its exposure fields cover the historical Phase 1 manifest. The Phase 6 official test remains frozen under D-018.

### Duplicate dispositions proposed for approval

- The stored manifest identifies three cross-label exact-byte clusters. The observation pairs are `273759787 / 273763128` (Cymodocea rotundata / Syringodium isoetifolium), `335368624 / 166419261` (Enhalus acoroides / Syringodium isoetifolium), and `61333018 / 61426326` (Halodule pinifolia / Halophila ovalis). Quarantine the conflicting image bytes from the new protocol unless a trusted label adjudication resolves them using permitted evidence. Recompute observation completeness and support after any quarantine. Preserve duplicate links and review separately whether surviving siblings share the same specimen or source.
- The Enhalus dHash candidate `305510651_1 / 388635752_2` was visually reviewed. The images show different photographs, so propose closing the same-photo flag without a grouping edge. Shared specimen identity was not established.
- The cross-label dHash candidate `330846955_1 / 19727455_2` remains unresolved because it contains a historical official test image. Exclude both observation groups from the nine-species benchmark while the link is unresolved. Do not reopen the protected image or infer identity from dHash alone.
- The historical dHash report covers the 1,632 selected photos. Approve a separate pairwise candidate audit for accessible eligible images before finalizing the pool. Record the audit scope and any protected gaps.

### Historical exposure and test claim

- The draft has 196 eligible observations with no selected Phase 1 row. They comprise 121 Enhalus acoroides observations (132 images) and 75 Halophila ovalis observations (82 images). The other six classes, including Halophila minor, have zero such observations. This is an upper bound under a Phase 1-only screen, before duplicate links or earlier exposure are considered. An eight-class holdout screened for historical use is infeasible within this draft pool.
- The October locked refit is a separate exposure source. Its run record contains aggregate support for 1,286 train, 254 validation and 254 test examples, and its entry point caps the unfiltered local listing before splitting. The record provides no per-photo assignments. Treat earlier exposure as unknown where row-level evidence is unavailable. Preserve known exposure through observation IDs and confirmed duplicate links.
- **Proposed decision:** For an eight-class claim about genuinely unseen observations, approve acquisition or designation of an independently sourced holdout with documented provenance and adequate support by class. If proceeding with the local pool, approve a more limited group-separated benchmark on previously studied data, with explicit historical exposure rules and claims. Resolve this before final pool selection or allocation.
- **Evidence:** [Handover and reproducible ledger](../../../../reports/ML_HANDOVER_REPORT.md), [Phase 1 manifest](../../../artifacts/candidates/phase-01/split_manifest.json), [stored dHash report](../../../artifacts/candidates/phase-01/near_duplicate_audit_thr8.json), [October locked refit](../../../artifacts/runs/20261014T120604669Z-svm/record.md), [locked refit entry point](../../../src/fit_locked.py).


## D-022 — Ninth-species photo eligibility

- **Type:** OPEN
- **Status:** License scope accepted for the noncommercial thesis. Photo-level species review remains open.
- **Objective:** Include *Thalassia hemprichii* in the new nine-species SVM protocol under study objective 1. Keep historical eight-class artifacts frozen.
- **Evidence:** The source and automated quality screens left 26 CC0/CC BY photos from 14 observations, or 182 photos from 119 observations with CC BY-NC included. Provisionally holding the 15 thumbnail-flagged photos leaves 22 photos from 14 observations in the first option, or 167 photos from 112 observations in the second. These are candidate counts pending species review. See the [handoff and review materials](../../../../reports/ML_HANDOVER_REPORT.md).
- **License scope confirmed by the project owner:** CC BY-NC photos are eligible for noncommercial thesis research. Keep per-photo creator credit, the source photo link, applicable license and link, and a note of modifications where relevant. Reassess eligibility for any use outside the approved scope. See the [Creative Commons license terms](https://creativecommons.org/licenses/by-nc/4.0/).
- **Review needed:** Record photo-level dispositions with a seagrass reviewer using the supplied triage CSV and contact sheets. A retained photo should show enough of the identified specimen to support its assigned label. Keep the two historical cross-label exact matches quarantined pending adjudication.
- **Next step:** Review the larger pool with CC BY-NC included. Recalculate independent support, duplicate links, and historical exposure for all nine classes before allocation.


## Decision template

```text
ID:
Type: STUDY | IMPLEMENTATION | OPEN | CONFLICT
Date:
Owner:
Context:
Decision:
Alternatives considered:
Consequences:
Evidence:
Status: PROPOSED | ACCEPTED | REJECTED | SUPERSEDED
```

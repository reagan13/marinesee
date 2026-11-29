# Acceptance Criteria — Seagrass SVM Improvement

**Document ID:** ACC-001  
**Status:** APPROVED — 18 Nov 2026  
**Prepared:** 18 Nov 2026

No phase is COMPLETED without evidence. "It works" is not evidence. A run
record, artifact, test output, or diff is evidence.

## 1. Program-level criteria

| ID | Criterion | Evidence |
|----|-----------|----------|
| AC-000 | Specifications approved before implementation. | Approval note in `reports/DECISIONS.md`. |
| AC-001 | Baseline reproduced and frozen. | Baseline run record + manifest hash. |
| AC-002 | Every experiment follows the protocol. | Run records complete; no invalid conditions. |
| AC-003 | Final model selected on validation only. | Selection report; test access log. |
| AC-004 | Official test score measured once for the selected model. | Final metrics file. |
| AC-005 | Final artifact loads and serves. | Load test + API contract test. |
| AC-006 | Existing app/API contract preserved. | Contract test results. |
| AC-007 | Final report is honest and complete. | `reports/FINAL_REPORT.md`. |
| AC-008 | Baseline artifacts untouched. | Hash comparison of v1/v2. |
| AC-009 | No images or secrets committed. | `git status` / review. |
| AC-010 | 85% only claimed if measured. | Final report matches metrics file. |

## 2. Phase criteria

### Phase 1 — Baseline and reproducibility

| ID | Criterion |
|----|-----------|
| AC-P1-01 | The approved commit, data root, environment, and seed are recorded. |
| AC-P1-02 | Listing, QC, dedup, cap, and split counts match the baseline record. |
| AC-P1-03 | Split manifest is written with file paths, labels, split assignment, and SHA-256. |
| AC-P1-04 | Baseline scores match the recorded values within the documented tolerance. |
| AC-P1-05 | Baseline artifact/record is preserved; nothing is overwritten. |
| AC-P1-06 | Metrics, run-record, and artifact schemas are frozen. |
| AC-P1-07 | Shared files are tagged as read-only for later agents. |
| AC-P1-08 | No test-guided tuning occurred. |
| AC-P1-09 | Near-duplicate cross-split risk is audited and reported; any split change is separately approved. |

**Phase 1 status (2026-11-18):** MET — evidence in `reports/PHASE_1_BASELINE.md`.
The threshold-8 audit found 5 cross-split near-duplicate groups; D-003 remains
open as a separate decision, so absolute test claims may be slightly optimistic.

### Phase 2 — Class imbalance

| ID | Criterion |
|----|-----------|
| AC-P2-01 | Controls and treatments use the frozen manifest. |
| AC-P2-02 | At least four configurations are compared: none, balanced weight, sampling, targeted augmentation. |
| AC-P2-03 | Validation/test augmentation is absent. |
| AC-P2-04 | Per-class support and macro F1 are reported. |
| AC-P2-05 | Winner beats its control by the agreed materiality threshold or is reported as no improvement. |
| AC-P2-06 | All runs have records and artifacts. |
| AC-P2-07 | Recommendation is written for Phase 6. |

**Phase 2 status (2026-11-19):** MET — five validation-only conditions compared on
the frozen manifest. The control is the winner; no treatment beat it by +0.005.
Test stayed locked. Evidence in `reports/PHASE_2_IMBALANCE.md`.

### Phase 3 — Augmentation

| ID | Criterion |
|----|-----------|
| AC-P3-01 | Six conditions are compared: none, current, geometric, photometric, combined, and one targeted variant. |
| AC-P3-02 | Augmentation is train-only and seeded. |
| AC-P3-03 | Real and augmented counts are reported per class. |
| AC-P3-04 | No source/copy crosses splits. |
| AC-P3-05 | Validation results are reported for every condition. |
| AC-P3-06 | Winner or no-improvement conclusion is recorded. |

**Status:** APPROVED — 19 Nov 2026. AC-P3-01..06 MET. Evidence: `reports/PHASE_3_AUGMENTATION.md`; `ml/artifacts/candidates/phase-03/`.

### Phase 4 — Feature engineering

| ID | Criterion |
|----|-----------|
| AC-P4-01 | Color, texture, and shape group ablations are reported. |
| AC-P4-02 | At least one morphology/segmentation candidate is tested. |
| AC-P4-03 | At least one selection or dimensionality-reduction candidate is tested. |
| AC-P4-04 | Feature length and indices match the exported `feature_spec.json`. |
| AC-P4-05 | Train and inference use the same feature version. |
| AC-P4-06 | Validation improvements or no-improvement conclusion are recorded. |
| AC-P4-07 | No learned/deep feature representation was introduced. |

**Status:** APPROVED — 19 Nov 2026. AC-P4-01..07 MET. Evidence: `reports/PHASE_4_FEATURE_ENGINEERING.md`; `ml/artifacts/candidates/phase-04/`. No feature improvement; carry `F0_v3_control` (D-015).

### Phase 5 — SVM optimization

| ID | Criterion |
|----|-----------|
| AC-P5-01 | RBF and linear kernels are compared. |
| AC-P5-02 | `C` and `gamma` are searched on validation only. |
| AC-P5-03 | At least one class-weight configuration is compared. |
| AC-P5-04 | Selection uses validation macro F1 with documented tie-breaks. |
| AC-P5-05 | Test split was not read. |
| AC-P5-06 | Winner beats control by the agreed materiality threshold or is reported as no improvement. |

**Status:** APPROVED — 19 Nov 2026 (D-016). AC-P5-01..06 MET. Evidence: `reports/PHASE_5_SVM_OPTIMIZATION.md`; `ml/artifacts/candidates/phase-05/`. No improvement; retain `S0_control_rbf_C100_g0.01_none`.

### Phase 6 — Evaluation and selection

| ID | Criterion |
|----|-----------|
| AC-P6-01 | All approved candidates are compared on the same validation split. |
| AC-P6-02 | Confusion matrices and per-class results are analyzed. |
| AC-P6-03 | Selection is justified by validation results only. |
| AC-P6-04 | Selected model is scored once on the frozen test split. |
| AC-P6-05 | Raw and accepted-photo metrics are reported separately. |
| AC-P6-06 | 85% status is stated explicitly as met or unmet. |
| AC-P6-07 | No post-test tuning occurred. |

**Status:** APPROVED — 19 Nov 2026 (D-019). AC-P6-01..07 MET. Selected `P5-S0_control_rbf_C100_g0.01_none`; freeze SHA-256 `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4`. Official test scored once: `245` rows loaded/scored; raw accuracy `0.493878`, raw macro F1 `0.405690`; accepted accuracy `0.600000` at coverage `0.591837`; 85% UNMET for raw, accepted, and accepted-with-coverage>=30%. AC-P6-06 is MET because the status is stated explicitly as UNMET. Evidence: `reports/PHASE_6_SELECTION.md`; `ml/artifacts/candidates/phase-06/`; `ml/artifacts/candidates/phase-06/official_test/`.

### Phase 7 — Integration

| ID | Criterion |
|----|-----------|
| AC-P7-01 | Final artifact contains model, label map, feature spec, metrics, and provenance. |
| AC-P7-02 | Artifact loads without the training dataset. |
| AC-P7-03 | `POST /api/v1/identify` returns the existing contract keys and types. |
| AC-P7-04 | `GET /api/v1/health` reports the expected model. |
| AC-P7-05 | Flutter app requires no code change to consume the result. |
| AC-P7-06 | Baseline v1/v2 artifacts are unchanged. |
| AC-P7-07 | Final report includes measured results, limitations, and commit hash. |
| AC-P7-08 | Documentation conflicts are updated or explicitly carried forward. |

## 3. Evidence format

Each completed criterion must link to at least one of:

- run record path;
- metrics JSON path;
- artifact path;
- test command and output;
- diff/commit;
- decision record.

## 4. Status definitions

| Status | Meaning |
|--------|---------|
| NOT_STARTED | No work begun. |
| IN_PROGRESS | Work underway. |
| BLOCKED | Cannot proceed; reason recorded. |
| REVIEW_REQUIRED | Deliverables submitted; orchestrator review pending. |
| APPROVED | Reviewed and accepted; dependents may start. |
| COMPLETED | Merged, documented, and all criteria evidenced. |

## 5. Non-negotiable failures

Any of these makes a phase fail regardless of score:

- validation/test augmentation;
- test-guided tuning;
- split or label change without approval;
- second preprocessing/feature path;
- baseline overwrite;
- unverified accuracy claim;
- app/API contract break.

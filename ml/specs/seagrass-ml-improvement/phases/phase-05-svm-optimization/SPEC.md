# Phase 5 SPEC — SVM Optimization

**Phase ID:** P5  
**Status:** APPROVED — 19 Nov 2026 (D-016)  
**Owner:** Agent 5  
**Branch:** `exp/05-svm-optimization`  
**Depends on:** Phase 1 APPROVED; Phase 4 control APPROVED (D-015)

## 0. Result (validation only)

- Control and winner: `S0_control_rbf_C100_g0.01_none`; val accuracy `0.538776`, macro F1 `0.474437`.
- Delta vs control: `0.000000`; no candidate cleared `+0.005`; no improvement.
- Test split locked: `245` rows counted, `0` loaded. Evidence: `reports/PHASE_5_SVM_OPTIMIZATION.md`.

## 1. Purpose

Determine whether SVM configuration changes improve validation generalization
for the approved feature contract, without changing the classifier family or
using the test split.

## 2. Problem statement

The approved control RBF SVM (`C=100`, `gamma=0.01`, `class_weight=None`) reaches
100% training accuracy and 53.9% validation accuracy. The validation search
already explored a grid, but it was coupled to one feature version and did not
isolate kernel, regularization, and class-weight effects.

## 3. Scope

In scope, with the frozen split and feature version:

- RBF vs linear kernels.
- `C` search.
- `gamma` search.
- Regularization/soft-margin behavior through `C`.
- Class-weight configurations.
- Declared kernel/parameter interactions.
- Final refit with `probability=True`.

Out of scope:

- Non-SVM classifiers.
- Neural networks or ensembles that change the classifier family.
- Feature changes.
- Augmentation/imbalance changes.
- Test-guided search.
- Modifying the frozen grid semantics for other phases.

## 4. Dependencies

- Phase 1 manifest and schemas.
- `ml/src/train_svm.py` and `ml/src/tune_svm.py`.
- Selected feature version from Phase 1 or an approved Phase 4 winner.
- Test split not accessed.

## 5. Technical requirements

1. Search only on the validation split.
2. Keep the feature version fixed within a comparison.
3. Declare the search space before running.
4. Tune with `probability=False`; refit the winner with `probability=True`.
5. Selection metric: validation macro F1; tie-break validation accuracy, then
   smaller `C`, then declared grid order.
6. Report train/validation gap for each candidate.
7. Do not read test precision, recall, or confusion.
8. Record the full grid, not only the winner.
9. Keep the baseline configuration as a control.
10. If testing class weights, record the interaction with `C`/`gamma`.

## 6. Tasks

See `TASKS.md`. Summary:

- Declare kernels, grid, and class-weight conditions.
- Run the validation search.
- Analyze stability, gap, and per-class effects.
- Refit the winner and freeze it for Phase 6.
- Recommend a winner or no improvement.

## 7. Expected code changes

Allowed:

- New module/config under `ml/experiments/seagrass_ml/svm/`.
- Tests for validation-only selection and deterministic search.
- Phase report and experiment-log entries.

Not allowed without approval:

- Editing shared `ml/src/tune_svm.py` or `train_svm.py`.
- Changing the manifest, features, or labels.
- Writing to baseline artifacts.
- Reading test data.

## 8. Testing requirements

- The search function never receives test data.
- Candidate runs are deterministic under the fixed seed.
- The winner's parameters are re-fit with probability enabled.
- Metrics validate against the frozen schema.
- The baseline control is included.
- No shared file changed.

## 9. Deliverables

- Declared search space and configs.
- Full validation results table.
- Winner artifact for Phase 6 (candidate, not production).
- Recommendation and limitations.
- Updated experiment log.

## 10. Acceptance criteria

- AC-P5-01 through AC-P5-06 in `ACCEPTANCE_CRITERIA.md`.
- Both RBF and linear are compared.
- `C` and `gamma` are searched on validation only.
- At least one class-weight condition is compared.
- Test was not read.

## 11. Risks

| Risk | Mitigation |
|------|------------|
| Large grid overfits validation. | Keep the declared grid modest; report gap and stability. |
| High `C` simply memorizes train. | Treat large gaps as a warning, not a win. |
| `gamma` scale differs by feature version. | Re-declare ranges per feature version. |
| Probability calibration changes confidence. | Refit with probability and re-freeze the threshold on validation. |
| Class weights interact with `C`. | Declare interaction; do not attribute a gain to one factor blindly. |

## 12. Definition of Done

The phase is done when the declared search is complete, evidence is recorded,
the winner is frozen for Phase 6, and the orchestrator marks it APPROVED. A
higher validation score with a larger train/validation gap is not automatically
a better model.

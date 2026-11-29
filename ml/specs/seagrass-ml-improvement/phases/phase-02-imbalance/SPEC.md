# Phase 2 SPEC — Class Imbalance

**Phase ID:** P2  
**Status:** COMPLETED / APPROVED — 19 Nov 2026  
**Owner:** Agent 2  
**Branch:** `exp/02-imbalance`  
**Depends on:** Phase 1 APPROVED

## 1. Purpose

Determine whether class-imbalance treatment improves validation generalization
for the eight-class SVM, without changing the classifier, feature version, or
split.

## 2. Problem statement

The training set is imbalanced. Macro F1 and small-class support are weak:
`halophila_minor` has 4 test photos and scored 0.000 F1 in the baseline, while
`enhalus_acoroides` and `halophila_ovalis` dominate the count. Class weighting is
already `balanced`; it is not known whether that is the best treatment or whether
controlled sampling or targeted copies help.

## 3. Scope

In scope, with all other factors fixed:

- No treatment control.
- Existing `class_weight="balanced"`.
- Alternative class-weight configurations.
- Controlled train-only undersampling of majority classes.
- Controlled train-only oversampling/duplication of minority classes.
- Targeted train-only augmentation using existing primitives.

Out of scope:

- Changing the augmentation family (Phase 3).
- Changing features (Phase 4).
- Changing the SVM grid beyond the fixed configuration (Phase 5).
- Changing the split, labels, or QC.
- Synthetic pixels, GANs, SMOTE on image space, or learned models.
- Validation/test augmentation or sampling.

## 4. Dependencies

- Phase 1 manifest and baseline record.
- Frozen metrics and run-record schemas.
- Shared pipeline unchanged.
- Test split not accessed.

## 5. Technical requirements

1. Use the frozen manifest and the same feature version as the control.
2. Apply every treatment to the training split only.
3. Keep validation and test untouched, including their class distribution.
4. Use seed 42 for sampling and copy selection.
5. Record real and post-treatment class counts.
6. Use validation macro F1 as the primary metric.
7. Report per-class precision/recall/F1/support.
8. Run at least four configurations: control, balanced weight, sampling,
   targeted augmentation.
9. Change one primary factor per comparison.
10. Compare against the Phase 1 baseline and the phase control.

## 6. Tasks

See `TASKS.md`. Summary:

- Define imbalance configs.
- Implement train-only treatment hooks.
- Run control and treatments on the frozen split.
- Analyze per-class effects and confusion changes.
- Recommend a winner or no improvement.

## 7. Expected code changes

Allowed:

- New module/config under `ml/experiments/seagrass_ml/imbalance/`.
- Tests for train-only application, determinism, and class counts.
- Phase report in the experiment log.

Not allowed without approval:

- Editing shared `ml/src` files.
- Editing the manifest.
- Editing `ml/artifacts/v1` or `v2`.
- Changing validation/test.

## 8. Testing requirements

- Treatment functions are deterministic under seed 42.
- Validation and test indices/hashes are identical to the manifest.
- Class counts before and after treatment are recorded.
- No augmented copy is derived from a validation/test image.
- The SVM configuration is identical across the compared conditions except for
  the studied factor.
- Metrics files validate against the frozen schema.

## 9. Deliverables

- Imbalance configs and code.
- Run records for every condition.
- Per-condition validation metrics and confusion matrices.
- A recommendation: promote, reject, or no improvement.
- Updated `reports/EXPERIMENT_LOG.md`.

## 10. Acceptance criteria

- AC-P2-01 through AC-P2-07 in `ACCEPTANCE_CRITERIA.md`.
- At least four conditions are compared.
- The winner is either materially better on validation or honestly reported as
  no improvement.
- No validation/test distribution was modified.

## 11. Risks

| Risk | Mitigation |
|------|------------|
| Oversampling duplicates overfit. | Keep copies train-only; report real vs copied counts. |
| Undersampling discards useful data. | Compare against control; report per-class support. |
| Targeted augmentation confounds Phase 3. | Use only existing primitives and declare it as a separate condition. |
| Tiny classes make gains unstable. | Report support and avoid strong claims from 3–4 photos. |
| Class weights interact with SVM parameters. | Fix SVM parameters; defer interaction to Phase 5. |

## 12. Definition of Done

The phase is done when the required conditions are run, evidence is complete,
the recommendation is recorded, and the orchestrator marks it APPROVED. A single
lucky validation score is not a winner.

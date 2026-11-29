# Phase 3 SPEC — Data Augmentation

**Phase ID:** P3  
**Status:** COMPLETED / APPROVED — 19 Nov 2026  
**Owner:** Agent 3  
**Branch:** `exp/03-augmentation`  
**Depends on:** Phase 1 APPROVED

## 1. Purpose

Determine which train-only augmentation policy best improves validation
generalization for the existing SVM and feature contract.

## 2. Problem statement

The current curated augmenter applies flip, small rotations, scale, and
brightness with at most three copies per photo. It is not known whether those
transforms help, hurt, or are redundant with class weighting. The baseline still
overfits heavily.

## 3. Scope

In scope, with all other factors fixed:

1. No augmentation.
2. Current curated augmentation.
3. Geometric-only augmentation.
4. Photometric-only augmentation.
5. Controlled combined augmentation.
6. One targeted variant for the weakest classes.

Out of scope:

- Validation/test augmentation.
- New synthetic scenes or generative models.
- Mixup, CutMix, GANs, or learned augmentation.
- Changing the split, labels, feature version, or SVM grid.
- Changing hue unless explicitly approved.

## 4. Dependencies

- Phase 1 manifest, schemas, and baseline.
- Existing augment primitives in `ml/src/preprocess.py` and `ml/src/augment.py`.
- Test split not accessed.

## 5. Technical requirements

1. Augmentation is applied after the split and only to train.
2. Every augmented copy records its source photo ID.
3. No source/copy pair crosses splits.
4. At most the declared copy budget per source.
5. Seed 42 controls which kinds are selected.
6. All conditions use the same real train images and validation set.
7. Report real and augmented counts per class.
8. Keep hue unchanged unless a photometric hypothesis is approved.
9. Use validation macro F1 as the primary metric.

## 6. Tasks

See `TASKS.md`. Summary:

- Declare conditions and budgets.
- Implement configurable train-only augmentation.
- Run all conditions on the frozen split.
- Analyze per-class and confusion effects.
- Recommend a winner or no improvement.

## 7. Expected code changes

Allowed:

- New module/config under `ml/experiments/seagrass_ml/augmentation/`.
- Tests for train-only application, source tracking, and determinism.
- Phase report and experiment-log entries.

Not allowed without approval:

- Editing shared `ml/src/augment.py` or `preprocess.py` semantics.
- Editing the manifest.
- Editing `ml/artifacts/v1` or `v2`.
- Any change to validation/test.

## 8. Testing requirements

- Augmentation is reproducible under seed 42.
- Validation/test hashes are unchanged from the manifest.
- Each augmented image maps to a train source.
- No augmented copy of a validation/test image exists.
- The same feature extractor is used for all conditions.
- Copy budgets and class counts match the declared config.

## 9. Deliverables

- Six condition configs and code.
- Run records and validation metrics for each condition.
- Per-class counts: real, augmented, total.
- Recommendation with evidence.
- Updated experiment log.

## 10. Acceptance criteria

- AC-P3-01 through AC-P3-06 in `ACCEPTANCE_CRITERIA.md`.
- All six conditions are reported.
- Validation and test remain unaugmented.
- The winner is material or the null result is explicit.

## 11. Risks

| Risk | Mitigation |
|------|------------|
| Brightness shifts alter color features. | Keep hue fixed; report the effect on color-sensitive classes. |
| Rotation introduces border fill that confuses shape. | Record fill policy and check blade classes. |
| More copies increase runtime. | Set budgets and report runtime. |
| Augmentation hides near-duplicate leakage. | Keep source tracking and flag the D-003 risk. |
| Targeted augmentation overlaps Phase 2. | Declare it as a distinct condition and do not combine conclusions. |

## 12. Definition of Done

The phase is done when all conditions are run on the frozen split, evidence is
complete, the recommendation is recorded, and the orchestrator marks it
APPROVED.

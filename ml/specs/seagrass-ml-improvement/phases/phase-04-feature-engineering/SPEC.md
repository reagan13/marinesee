# Phase 4 SPEC — Feature Engineering

**Phase ID:** P4  
**Status:** APPROVED — 19 Nov 2026 (no feature improvement; carry `F0_v3_control`; D-015)  
**Owner:** Agent 4  
**Branch:** `exp/04-feature-engineering`  
**Depends on:** Phase 1 APPROVED; Phase 3 `A2_current` control

## 1. Purpose

Determine whether the handcrafted feature representation can be improved for
generalization without leaving the study's color, texture, and shape method.

## 2. Problem statement

The baseline uses 156 features (v3): HSV histograms and moments, GLCM texture,
plant-mask shape, and blade/tip descriptors. Training accuracy is 100% while
validation is 53.9%, suggesting either features that overfit, redundant
dimensions, or preprocessing that loses discriminative blade information.

## 3. Scope

In scope, with the split and SVM configuration held fixed:

- Color-group ablation.
- GLCM texture-group ablation.
- Shape-group ablation.
- Morphology/blade descriptor candidates.
- Segmentation/crop quality candidates.
- Feature selection fitted on train only.
- Dimensionality reduction fitted on train only.
- At least one combined candidate.

Out of scope:

- CNN embeddings, autoencoders, learned representations, or transfer learning.
- Raw-pixel models.
- Changing labels or species.
- Changing the classifier.
- Fitting selection/PCA on validation or test.
- Overwriting v2/v3 feature specs.

## 4. Dependencies

- Phase 1 manifest and schemas.
- `ml/src/features.py` and `ml/src/leaf_focus.py`.
- Shared preprocessing contract.
- Test split not accessed.

## 5. Technical requirements

1. Start from the frozen manifest and preparer.
2. New feature sets get new version identifiers; v2 and v3 remain intact.
3. Each candidate reports length, index map, and version.
4. Feature selection and PCA are fitted on train only, then applied to validation.
5. Validation is used for comparison; test is not read.
6. All candidates use the same SVM configuration as the control.
7. Report per-class metrics and supports.
8. Segmentation changes must be applied identically at train and inference.
9. No candidate may depend on file names, folder order, or metadata unavailable
   at inference.

## 6. Tasks

See `TASKS.md`. Summary:

- Declare feature candidates and version names.
- Implement candidate extractors without changing v2/v3.
- Run ablations and candidates.
- Analyze per-class and confusion effects.
- Recommend a winner or no improvement.

## 7. Expected code changes

Allowed:

- New module/config under `ml/experiments/seagrass_ml/features/`.
- Candidate feature extractors and selectors in the owned directory.
- Tests for length, finiteness, train-only fitting, and train/inference parity.
- Phase report and experiment-log entries.

Not allowed without approval:

- Editing shared `ml/src/features.py` semantics.
- Removing or renaming v2/v3.
- Editing the manifest or baseline artifacts.
- Changing validation/test.

## 8. Testing requirements

- Candidate vector length is fixed and finite for leaf, blank, and noise frames.
- Train and inference candidate extraction produce identical vectors for the
  same image.
- Selector/PCA never sees validation or test during fitting.
- Ablation lengths match the declared spec.
- Candidate artifacts carry the matching `feature_spec.json`.
- All runs use the same split and SVM config.

## 9. Deliverables

- Candidate configs and extractors.
- Run records for control, ablations, and candidates.
- `feature_spec.json` for each candidate.
- Recommendation with evidence.
- Updated experiment log.

## 10. Acceptance criteria

- AC-P4-01 through AC-P4-07 in `ACCEPTANCE_CRITERIA.md`.
- Required ablations and at least one morphology/segmentation and one
  selection/reduction candidate are reported.
- No leakage in selection/reduction.
- v2/v3 remain unchanged.

## 11. Risks

| Risk | Mitigation |
|------|------------|
| Repeated validation comparisons overfit the validation set. | Limit candidates and declare them in advance. |
| Feature selection leaks validation information. | Fit on train only; test parity checks. |
| Segmentation changes break inference. | One shared extractor; parity tests. |
| GLCM/feature computation is slow. | Cache per-image features and report runtime. |
| New features inflate length without benefit. | Use ablation and selection; report null results. |

## 12. Definition of Done

The phase is done when required ablations and candidates are run, the evidence
is complete, the recommendation is recorded, and the orchestrator marks it
APPROVED. A candidate that only works with test-tuned selection is invalid.

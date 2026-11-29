# Experiment Protocol — Seagrass SVM Improvement

**Document ID:** PROTO-001  
**Status:** APPROVED — 18 Nov 2026  
**Prepared:** 18 Nov 2026

This protocol is mandatory for every experiment. An experiment that violates it
is invalid and cannot be used for selection or integration.

## 1. Baseline reproduction

Baseline configuration:

| Item | Value |
|------|-------|
| Run | `20261106T172238348Z-svm` |
| Classifier | RBF SVM, `C=100`, `gamma=0.01` |
| Features | v3, 156 numbers |
| Class weight | `balanced` |
| Probability | `True` |
| Seed | 42 |
| Split | Stratified 70/15/15 |
| Data root | `assets/species/Seagrass` (local) |
| Max per class | 400 |
| Augmentation | Curated, train-only, ≤ 3 copies/photo |
| Validation macro F1 | 0.4744 |
| Validation accuracy | 0.5388 |
| Test accuracy | 0.4939 |
| Test macro F1 | 0.4059 |
| Retake threshold | 0.44 |
| Accepted test accuracy / coverage | 0.600 / 0.592 |

Reproduction rules:

- Run from a clean checkout of the approved commit.
- Use the same data root and the same split function/seed.
- Record package versions.
- The split and per-split counts must match exactly.
- Metrics must match the baseline record; small floating-point variation is
  acceptable only if attributable to a documented library-version difference.
- A material mismatch is a blocker, not a new baseline. Record it in
  `reports/DECISIONS.md` and ask the orchestrator.

A reproduction is **not** an improvement and cannot be promoted.

## 2. Controlled experiment methodology

- Change one primary factor per experiment.
- Keep the split manifest, feature version, preprocessing, and metric code fixed
  unless the phase explicitly studies that factor.
- Compare against the current phase best and the Phase 1 baseline.
- Use the same validation set for every candidate in a phase.
- Do not compare numbers from different data roots, seeds, or feature versions
  as if they were the same experiment.
- Report all candidates, not only the winner.
- Every claim must point to a run record and artifact.

## 3. Random seed policy

- Default seed: 42.
- Seeds must control split, cap, augmentation selection, and any sampling.
- A multi-seed robustness check is allowed in Phase 6 and must be declared in
  advance.
- Do not search seeds to improve a score. Seed changes are recorded decisions,
  not tuning knobs.

## 4. Split policy

- Frozen stratified 70/15/15, seed 42.
- The split is computed from the deduplicated, capped list.
- The Phase 1 manifest records every file path, label, and split assignment plus
  a SHA-256 manifest hash.
- Validation is the only selection split.
- Test is locked until Phase 6.
- Any experiment that changes the split is a separate, approved experiment and
  cannot be mixed with a model comparison.

### Leakage checks

Required before any experiment batch:

1. Exact-byte duplicates are removed before the split.
2. No augmented copy exists in validation or test.
3. No source image and its near-duplicate cross splits, subject to D-003.
4. Class labels are unchanged.
5. Test file hashes are identical to the frozen manifest.

A failure blocks the experiment.

## 5. Augmentation policy

- Train only.
- Applied after the split.
- Reproducible from the seed.
- Hue changes are not allowed unless a phase explicitly tests a photometric
  hypothesis and the decision is approved.
- Validation and test remain untouched.
- Augmentation must not be used to "fix" a bad split.
- Report the number of real and augmented images per class.

## 6. Cross-validation policy

- The primary protocol is a single frozen holdout. Cross-validation does not
  replace the holdout result.
- Optional k-fold CV may be run on the training split (or train+validation) for
  stability estimates only.
- The test split is never included in CV.
- CV results are supporting evidence, not a promotion criterion.
- Any CV use must be declared before running and logged in the run record.

## 7. Hyperparameter selection

- Selection metric: validation macro F1.
- Tie-break: higher validation accuracy, then smaller `C`.
- The test split must not be an input to the search function.
- Search space must be declared before running.
- A candidate selected on validation cannot be replaced because its test score
  is higher; the test score is a report, not a selector.
- If a phase studies class weights, fix the other SVM parameters or declare the
  interaction as part of the experiment.

## 8. Metrics

Required per run:

| Metric | Scope |
|--------|-------|
| Accuracy | train, validation, test |
| Macro F1 | train, validation, test |
| Per-class precision/recall/F1/support | validation, test |
| Confusion matrix | validation, test |
| Train/validation macro F1 gap | overall |
| Retake threshold | frozen on validation |
| Accepted accuracy and coverage | validation, test |
| Counts | listed, kept, dropped, real train, augmented train, per split |
| Runtime | fit and total |

Important: macro F1 gives each class equal weight even when support is tiny.
Always report supports. Do not report a single aggregate as if all classes were
equally reliable.

## 9. Model selection

A candidate can be proposed to Phase 6 only if:

1. It follows this protocol.
2. It has a complete run record.
3. Its validation macro F1 is at least +0.005 absolute above its phase control
   (proposed materiality threshold; requires approval).
4. It does not reduce validation accuracy materially.
5. It preserves the feature/inference contract.

Phase 6 selects among approved phase winners using validation results only.
The final test score is measured once and reported as-is.

## 10. Test-set protection

- Default: test is read only in Phase 6 for the final selected configuration.
  Phase 7 reuses the frozen official metrics; a refit for packaging requires an
  approved decision and its own one-time official evaluation.
- Exception `D-010`: Phase 1 may score the frozen test split once **only** to
  verify the recorded baseline reproduction. The score is evidence-only and may
  not influence any model, feature, augmentation, threshold, or split decision.
  This exception does not authorize test access in Phases 2–5. Any run using it
  must cite `D-010` and label the test metrics "authorized baseline
  reproduction".
- Do not print, inspect, or summarize per-test-image errors before selection.
- Do not iterate on the model after seeing the test score.
- If a test run fails for technical reasons, fix the technical failure and rerun
  the same frozen configuration; record the reason.
- Any test-guided change invalidates the test claim and requires a new,
  untouched evaluation.

## 11. Run record template

Every experiment writes a record with:

```text
experiment_id:
phase:
owner:
date:
commit:
data_root:
manifest_sha256:
seed:
feature_version:
config:
changed_factor:
control_id:
command:
environment (python, numpy, scikit-learn, scikit-image, scipy, pillow, joblib):
counts (listed / kept / dropped / per split / per class):
real vs augmented train counts:
validation metrics:
test metrics (only if allowed):
threshold / coverage:
runtime:
artifacts:
known limitations:
acceptance status:
recommended next action:
```

## 12. Invalid experiment conditions

An experiment is invalid if any of these is true:

- validation or test was augmented;
- test was used for tuning or selection;
- split differs from the frozen manifest without approval;
- labels changed without approval;
- a second preprocessing or feature path was used;
- results are reported without a run record;
- a score is copied from a different data root or feature version;
- baseline artifact was overwritten;
- the app/API response contract was changed without approval.

## 13. Promotion and reporting rules

- Report validation results first.
- Report test results only after selection.
- Report raw test accuracy and accepted-photo accuracy separately.
- Never state or imply 85% unless the frozen test measurement meets it.
- Report negative and neutral results; they are valid findings.
- Record decisions and limitations in `reports/DECISIONS.md` and the final report.

## 14. Reproducibility tolerance

- Same environment and seed: split and counts should match exactly.
- Same code and seed across library versions: metrics may differ slightly; record
  the version delta and do not treat the difference as a model improvement.
- Different data roots are different experiments, even with the same seed.

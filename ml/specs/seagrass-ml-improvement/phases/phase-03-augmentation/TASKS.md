# Phase 3 TASKS — Data Augmentation

**Owner:** Agent 3  
**Branch:** `exp/03-augmentation`  
**Depends on:** Phase 1 APPROVED  
**Frozen contract:** manifest, feature version, SVM config, metrics schema

## Pre-flight

- [ ] P3-T01 Read all required specs and the Phase 1 freeze report.
- [ ] P3-T02 Confirm the manifest hash matches the frozen value.
- [ ] P3-T03 Inspect `ml/src/augment.py`, `preprocess.py`, and the baseline
      augment record.
- [ ] P3-T04 Confirm the test split will not be read.

## Design

- [ ] P3-T05 Declare the no-augmentation condition.
- [ ] P3-T06 Declare the current-curated condition.
- [ ] P3-T07 Declare the geometric-only condition and kinds.
- [ ] P3-T08 Declare the photometric-only condition and limits.
- [ ] P3-T09 Declare the controlled combined condition.
- [ ] P3-T10 Declare the targeted-weakest-class condition.
- [ ] P3-T11 Declare copy budgets and materiality threshold.

## Implementation

- [ ] P3-T12 Implement configurable augmentation under the experiment area.
- [ ] P3-T13 Track every copy's source photo ID.
- [ ] P3-T14 Assert no source/copy crosses splits.
- [ ] P3-T15 Assert validation/test hashes are unchanged.
- [ ] P3-T16 Emit real, augmented, and total counts per class.
- [ ] P3-T17 Emit a complete run record per condition.

## Runs

- [ ] P3-T18 Run none.
- [ ] P3-T19 Run current.
- [ ] P3-T20 Run geometric-only.
- [ ] P3-T21 Run photometric-only.
- [ ] P3-T22 Run combined.
- [ ] P3-T23 Run targeted.
- [ ] P3-T24 Confirm identical validation data across runs.

## Analysis

- [ ] P3-T25 Compare validation macro F1 and accuracy to control.
- [ ] P3-T26 Compare per-class precision/recall/F1/support.
- [ ] P3-T27 Inspect confusion changes for blade/color-sensitive classes.
- [ ] P3-T28 Check train/validation gap and runtime.
- [ ] P3-T29 Decide winner or no improvement.

## Evidence and handoff

- [ ] P3-T30 Write the phase report with evidence paths.
- [ ] P3-T31 Update `reports/EXPERIMENT_LOG.md`.
- [ ] P3-T32 List requested decisions or shared changes.
- [ ] P3-T33 Submit the handoff template.
- [ ] P3-T34 Orchestrator review and status decision.

## Exit checklist

- [ ] AC-P3-01 through AC-P3-06 are evidenced.
- [ ] Validation/test were never augmented.
- [ ] No test data was read.
- [ ] No shared file was edited.

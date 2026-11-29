# Phase 5 TASKS — SVM Optimization

**Status:** APPROVED — 19 Nov 2026 (D-016)  
**Owner:** Agent 5  
**Branch:** `exp/05-svm-optimization`  
**Depends on:** Phase 1 APPROVED; Phase 4 control APPROVED (D-015)  
**Frozen contract:** manifest, feature version, metrics schema

## Pre-flight

- [x] P5-T01 Read all required specs and the Phase 1 freeze report.
- [x] P5-T02 Confirm the manifest hash matches the frozen value.
- [x] P5-T03 Inspect `ml/src/train_svm.py`, `tune_svm.py`, and the baseline
      tuning record.
- [x] P5-T04 Confirm the test split will not be read.

## Design

- [x] P5-T05 Declare the baseline control.
- [x] P5-T06 Declare the RBF grid.
- [x] P5-T07 Declare the linear grid.
- [x] P5-T08 Declare class-weight conditions.
- [x] P5-T09 Declare any additional SVM kernel only if approved.
- [x] P5-T10 Declare the selection and tie-break rule.
- [x] P5-T11 Declare the materiality threshold.

## Implementation

- [x] P5-T12 Implement search config under the owned SVM experiment area.
- [x] P5-T13 Assert the search receives no test data.
- [x] P5-T14 Emit a full validation results table.
- [x] P5-T15 Emit a complete run record per candidate.
- [x] P5-T16 Refit the winner with probability enabled.
- [x] P5-T17 Freeze the winner threshold on validation.

## Runs

- [x] P5-T18 Run the baseline control.
- [x] P5-T19 Run the RBF grid.
- [x] P5-T20 Run the linear grid.
- [x] P5-T21 Run class-weight conditions.
- [x] P5-T22 Run declared interactions.
- [x] P5-T23 Confirm identical split and feature version across runs.

## Analysis

- [x] P5-T24 Compare validation macro F1 and accuracy.
- [x] P5-T25 Compare train/validation gaps.
- [x] P5-T26 Compare per-class results for the weakest classes.
- [x] P5-T27 Check stability of the top candidates.
- [x] P5-T28 Decide winner or no improvement.

## Evidence and handoff

- [x] P5-T29 Write the phase report with evidence paths.
- [x] P5-T30 Update `reports/EXPERIMENT_LOG.md`.
- [x] P5-T31 List requested decisions or shared changes.
- [x] P5-T32 Submit the handoff template.
- [x] P5-T33 Orchestrator review and status decision. (D-016, APPROVED)

## Exit checklist

- [x] AC-P5-01 through AC-P5-06 are evidenced.
- [x] Test data was never read.
- [x] No shared file was edited.
- [x] Winner is frozen for Phase 6.

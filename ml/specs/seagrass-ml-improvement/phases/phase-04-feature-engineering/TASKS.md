# Phase 4 TASKS — Feature Engineering

**Status:** APPROVED  
**Owner:** Agent 4  
**Branch:** `exp/04-feature-engineering`  
**Depends on:** Phase 1 APPROVED; Phase 3 `A2_current` control  
**Frozen contract:** manifest, split, SVM config, metrics schema

## Pre-flight

- [x] P4-T01 Read all required specs and the Phase 1 freeze report.
- [x] P4-T02 Confirm the manifest hash matches the frozen value.
- [x] P4-T03 Inspect `ml/src/features.py`, `leaf_focus.py`, and
      `preprocess.py`.
- [x] P4-T04 Record v2/v3 lengths and indices.
- [x] P4-T05 Confirm the test split will not be read.

## Design

- [x] P4-T06 Declare the full-feature control.
- [x] P4-T07 Declare color-only, texture-only, and shape-only ablations.
- [x] P4-T08 Declare leave-one-group-out ablations.
- [x] P4-T09 Declare morphology/blade candidates.
- [x] P4-T10 Declare segmentation/crop candidates.
- [x] P4-T11 Declare feature-selection candidate(s).
- [x] P4-T12 Declare dimensionality-reduction candidate(s).
- [x] P4-T13 Assign candidate version names and index maps.
- [x] P4-T14 Declare the materiality threshold.

## Implementation

- [x] P4-T15 Implement candidates under the owned feature experiment area.
- [x] P4-T16 Keep v2/v3 extractors unchanged.
- [x] P4-T17 Fit selectors/PCA on train only.
- [x] P4-T18 Assert validation/test hashes are unchanged.
- [x] P4-T19 Emit candidate `feature_spec.json`.
- [x] P4-T20 Emit a complete run record per candidate.

## Runs

- [x] P4-T21 Run the full-feature control.
- [x] P4-T22 Run group ablations.
- [x] P4-T23 Run morphology candidates.
- [x] P4-T24 Run segmentation candidates.
- [x] P4-T25 Run selection candidates.
- [x] P4-T26 Run reduction candidates.
- [x] P4-T27 Run at least one combined candidate.

## Analysis

- [x] P4-T28 Compare validation macro F1 and accuracy to control.
- [x] P4-T29 Compare per-class precision/recall/F1/support.
- [x] P4-T30 Inspect confusion changes.
- [x] P4-T31 Check feature length, runtime, and train/validation gap.
- [x] P4-T32 Decide winner or no improvement.

## Evidence and handoff

- [x] P4-T33 Write the phase report with evidence paths.
- [x] P4-T34 Update `reports/EXPERIMENT_LOG.md`.
- [x] P4-T35 List requested decisions or shared changes.
- [x] P4-T36 Submit the handoff template.
- [x] P4-T37 Orchestrator review and status decision.

## Exit checklist

- [x] AC-P4-01 through AC-P4-07 are evidenced.
- [x] v2/v3 are unchanged.
- [x] No selector or PCA saw validation/test during fitting.
- [x] No test data was read.
- [x] No shared file was edited.

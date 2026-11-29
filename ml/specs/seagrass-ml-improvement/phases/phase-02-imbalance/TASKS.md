# Phase 2 TASKS — Class Imbalance

**Owner:** Agent 2  
**Branch:** `exp/02-imbalance`  
**Depends on:** Phase 1 APPROVED  
**Frozen contract:** manifest, feature version, SVM config, metrics schema

## Pre-flight

- [ ] P2-T01 Read all required specs and the Phase 1 freeze report.
- [ ] P2-T02 Confirm the manifest hash matches the frozen value.
- [ ] P2-T03 Inspect `ml/src/augment.py`, `preprocess.py`, `train_svm.py`, and
      `tune_svm.py` before writing code.
- [ ] P2-T04 Confirm the test split will not be read.

## Design

- [ ] P2-T05 Declare the control configuration.
- [ ] P2-T06 Declare the class-weight variants.
- [ ] P2-T07 Declare the sampling rule and per-class targets.
- [ ] P2-T08 Declare the targeted-augmentation rule using existing primitives.
- [ ] P2-T09 Declare the materiality threshold and success rule.

## Implementation

- [ ] P2-T10 Implement config loading under the imbalance experiment area.
- [ ] P2-T11 Implement train-only class weighting/sampling hooks.
- [ ] P2-T12 Implement targeted train-only copy selection with seed 42.
- [ ] P2-T13 Assert validation/test file hashes are unchanged.
- [ ] P2-T14 Emit real and treatment class counts.
- [ ] P2-T15 Emit a complete run record for each condition.

## Runs

- [ ] P2-T16 Run the no-treatment control.
- [ ] P2-T17 Run `class_weight="balanced"`.
- [ ] P2-T18 Run at least one alternative class-weight configuration.
- [ ] P2-T19 Run controlled sampling.
- [ ] P2-T20 Run targeted train-only augmentation.
- [ ] P2-T21 Confirm all runs use the same manifest and feature version.

## Analysis

- [ ] P2-T22 Compare validation macro F1 and accuracy against control.
- [ ] P2-T23 Compare per-class precision/recall/F1/support.
- [ ] P2-T24 Inspect confusion changes for the weakest classes.
- [ ] P2-T25 Check train/validation gap for each condition.
- [ ] P2-T26 Decide winner or no improvement using the declared rule.

## Evidence and handoff

- [ ] P2-T27 Write the phase report with evidence paths.
- [ ] P2-T28 Update `reports/EXPERIMENT_LOG.md`.
- [ ] P2-T29 List any requested decisions or shared changes.
- [ ] P2-T30 Submit the handoff template.
- [ ] P2-T31 Orchestrator review and status decision.

## Exit checklist

- [ ] AC-P2-01 through AC-P2-07 are evidenced.
- [ ] No test data was read or used.
- [ ] No shared file was edited.
- [ ] Recommendation is recorded and reproducible.

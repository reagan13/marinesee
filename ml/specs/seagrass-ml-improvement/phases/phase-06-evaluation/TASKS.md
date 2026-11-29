# Phase 6 TASKS — Evaluation and Selection

**Owner:** Agent 6  
**Branch:** `phase/06-evaluation`  
**Depends on:** Phases 2–5 APPROVED or waived  
**Authorization:** D-018 authorized exactly one official test run

**Status:** APPROVED — 19 Nov 2026 (D-019)  
**Selection:** D-017; official test access D-018; freeze `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4`  
**Official test:** raw accuracy `0.493878`, macro F1 `0.405690`; accepted accuracy `0.600000` at coverage `0.591837`; 85% UNMET.

## Pre-flight

- [x] P6-T01 Read all specs, phase reports, and the experiment log.
- [x] P6-T02 Verify each candidate has a complete run record and artifact.
- [x] P6-T03 Verify each candidate used the frozen manifest and feature contract.
- [x] P6-T04 Reject or flag non-comparable candidates. (none flagged)
- [x] P6-T05 Confirm no test data has been used so far.

## Comparison

- [x] P6-T06 Normalize metrics into one comparison table.
- [x] P6-T07 Compare validation macro F1 and accuracy.
- [x] P6-T08 Compare per-class precision/recall/F1/support.
- [x] P6-T09 Compare confusion matrices.
- [x] P6-T10 Compare train/validation gaps and runtime.
- [x] P6-T11 Run the declared stability check, if any. (none declared; noted)
- [x] P6-T12 Rank candidates using the stated rule.

## Selection and freeze

- [x] P6-T13 Select one configuration using validation only.
- [x] P6-T14 Write the selection justification and rejected alternatives.
- [x] P6-T15 Freeze config, feature spec, seed, and commit.
- [x] P6-T16 Hash the frozen config and manifest reference.
- [x] P6-T17 Obtain orchestrator authorization for the official test run. (D-018)

## Official test evaluation

- [x] P6-T18 Run the selected configuration on the frozen test split once.
- [x] P6-T19 Record raw accuracy and macro F1.
- [x] P6-T20 Record per-class metrics and confusion matrix.
- [x] P6-T21 Record the validation-frozen threshold, accepted accuracy, and coverage.
- [x] P6-T22 State whether the 85% line is met for raw and accepted results.
- [x] P6-T23 Confirm no config change after test access.
- [x] P6-T24 Archive the official metrics.

## Evidence and handoff

- [x] P6-T25 Write the Phase 6 selection report with evidence paths. (validation and official test)
- [x] P6-T26 Update `reports/EXPERIMENT_LOG.md`.
- [x] P6-T27 Update `reports/DECISIONS.md` for any selection decision. (D-017, D-018)
- [x] P6-T28 Submit the handoff template to Phase 7. (official test included)
- [x] P6-T29 Orchestrator review and status decision. (D-019, APPROVED)

## Exit checklist

- [x] AC-P6-01 through AC-P6-07 are evidenced.
- [x] Selection used validation only.
- [x] Test was scored once and is traceable.
- [x] No post-test tuning occurred.

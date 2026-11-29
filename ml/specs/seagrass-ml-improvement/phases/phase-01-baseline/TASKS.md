# Phase 1 TASKS — Baseline and Reproducibility

**Owner:** Agent 1  
**Branch:** `phase/01-baseline`  
**Depends on:** spec package approval  
**Rule:** Evidence is required for every checked item.

## Pre-flight

- [ ] P1-T01 Read the PRD, technical spec, architecture, experiment protocol,
      acceptance criteria, and orchestration doc.
- [ ] P1-T02 Inspect `ml/src/dataset_contract.py`, `preprocess.py`,
      `select_frames.py`, `split.py`, `augment.py`, `features.py`,
      `train_svm.py`, `tune_svm.py`, `train_curated.py`, `identify.py`, and
      `serve_identify.py`.
- [ ] P1-T03 Record the git commit, branch, Python version, and package versions.
- [ ] P1-T04 Confirm the approved data root and available disk space.
- [ ] P1-T05 Confirm `ml/artifacts/v1/**` and `ml/artifacts/v2/**` hashes before
      any run.

## Baseline reproduction

- [ ] P1-T06 Run the curated baseline pipeline without changing shared code.
      Evidence: command, log, exit status.
- [ ] P1-T07 Record listing, QC, dedup, cap, and per-class counts.
- [ ] P1-T08 Record split counts and verify 70/15/15 stratification.
- [ ] P1-T09 Record validation accuracy, validation macro F1, test accuracy, test
      macro F1, threshold, and coverage.
- [ ] P1-T10 Compare results with `20261106T172238348Z-svm`; document any delta.
- [ ] P1-T11 Confirm no test data influenced any choice.

## Manifest and schemas

- [ ] P1-T12 Implement a deterministic manifest builder under the common
      experiment area.
- [ ] P1-T13 Write the manifest with path, SHA-256, label, split, source folder,
      and QC/cap decision.
- [ ] P1-T14 Write and record the manifest SHA-256.
- [ ] P1-T15 Verify two builds produce the same manifest hash.
- [ ] P1-T16 Verify no file appears in more than one split.
- [ ] P1-T17 Verify no exact duplicate crosses splits.
- [ ] P1-T17a Audit near-duplicate groups and report cross-split risk (no split
      change without approval).
- [ ] P1-T18 Freeze the run-record schema.
- [ ] P1-T19 Freeze the metrics schema.
- [ ] P1-T20 Freeze the provenance schema.
- [ ] P1-T21 Write a sample record and validate it against the schemas.

## Evidence and freeze

- [ ] P1-T22 Write the Phase 1 baseline report with all evidence paths.
- [ ] P1-T23 List hashes of shared files and mark them read-only for later agents.
- [ ] P1-T24 Update `reports/EXPERIMENT_LOG.md` with the baseline entry.
- [ ] P1-T25 Update `reports/DECISIONS.md` with any baseline mismatch or open
      decision.
- [ ] P1-T26 Confirm no images, credentials, or bulky model files were added to git.
- [ ] P1-T27 Submit the handoff using the orchestration template.
- [ ] P1-T28 Orchestrator review and status change to APPROVED or
      REVIEW_REQUIRED.

## Exit checklist

- [ ] AC-P1-01 through AC-P1-09 are evidenced.
- [ ] Manifest hash and schema versions are recorded.
- [ ] Baseline artifacts are unchanged.
- [ ] Phase 2–5 agents have not started.

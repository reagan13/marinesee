# Phase 1 SPEC — Baseline and Reproducibility

**Phase ID:** P1  
**Status:** COMPLETED / APPROVED — 18 Nov 2026  
**Owner:** Agent 1  
**Branch:** `phase/01-baseline`  
**Depends on:** Human approval of this specification package

## 1. Purpose

Freeze a trustworthy baseline and the shared experiment contracts so later
phases compare like with like. No model improvement is attempted in this phase.

## 2. Problem statement

The repository has a recorded curated baseline, but it does not yet have:

- a frozen, hashable split manifest;
- a single run-record schema used by all agents;
- a documented artifact/provenance schema;
- a verified clean reproduction of the recorded scores;
- a protected copy/reference of the baseline artifact and record.

Without these, parallel experiments can silently use different splits, labels,
feature versions, or metrics.

## 3. Scope

In scope:

- Reproduce the recorded curated baseline.
- Freeze listing, QC, dedup, cap, and split behavior.
- Write the split manifest and its hash.
- Freeze metrics, run-record, and artifact schemas.
- Record the environment, data root, commit, and seeds.
- Audit near-duplicate photos and report cross-split risk (no split change).
- Mark shared files read-only for later agents.

Out of scope:

- Hyperparameter search.
- Feature changes.
- Augmentation changes.
- Imbalance treatment.
- Test-guided decisions.
- App or API changes.

## 4. Dependencies

- Approved `PRD.md`, `TECHNICAL_SPEC.md`, `ARCHITECTURE.md`,
  `EXPERIMENT_PROTOCOL.md`, and `ACCEPTANCE_CRITERIA.md`.
- Access to the approved dataset root.
- Python 3.12 environment with `ml/requirements.txt` installed.
- Existing baseline artifacts and run record.

## 5. Technical requirements

1. Use the existing shared pipeline. Do not reimplement preprocessing or features.
2. Record the exact commit of `ml/` used for the run.
3. Record Python and package versions.
4. Record the data root and per-class counts.
5. Verify the curated run counts against `20261106T172238348Z-svm`.
6. Produce a split manifest containing at least:
   - relative path or stable file identifier;
   - SHA-256 of file bytes;
   - label slug;
   - split assignment;
   - source class/folder;
   - cap/QC decision where relevant.
7. Write a deterministic manifest hash.
8. Freeze schemas for:
   - run record;
   - metrics JSON;
   - provenance JSON.
9. Preserve `ml/artifacts/v1/**` and `ml/artifacts/v2/**` unchanged.
10. Audit near-duplicates (for example perceptual hash groups) and report how
    many groups cross splits. This is a risk report, not a split change; any
    group-aware split requires an approved decision (D-003).
11. Do not read test data for any selection purpose.

## 6. Tasks

See `TASKS.md` for the executable checklist. Summary:

- Verify environment and commit.
- Reproduce the baseline pipeline.
- Compare counts and scores.
- Build and hash the manifest.
- Freeze schemas.
- Write the baseline freeze report.
- Submit for orchestrator review.

## 7. Expected code changes

Allowed:

- New files under `ml/experiments/seagrass_ml/common/` for manifest, run record,
  metrics, and schema validation.
- New baseline config under `ml/experiments/seagrass_ml/baseline/`.
- New tests for manifest determinism and leakage checks.
- Documentation updates in this spec package or `reports/`.

Not allowed without approval:

- Any change to `ml/src/dataset_contract.py`, `preprocess.py`, `features.py`,
  `split.py`, `train_svm.py`, `tune_svm.py`, `identify.py`, or
  `serve_identify.py`.
- Any change to `ml/artifacts/v1/**` or `ml/artifacts/v2/**`.
- Any app change.

## 8. Testing requirements

- Manifest determinism: two builds from the same inputs produce the same hash.
- Split integrity: counts match the baseline; no file appears in two splits.
- Leakage: no exact-byte duplicate crosses splits.
- Schema validation: a sample run record and metrics file pass the frozen schema.
- Smoke test: the selected baseline artifact loads and scores one image.
- Verify shared-file hashes before and after the phase are unchanged.

## 9. Deliverables

- `reports/PHASE_1_BASELINE.md` (or equivalent orchestrator-approved file).
- Split manifest and manifest hash.
- Frozen schema files.
- Near-duplicate audit summary (report only).
- Baseline reproduction run record.
- Provenance sample.
- Updated `reports/EXPERIMENT_LOG.md`.
- List of shared-file hashes.

## 10. Acceptance criteria

- AC-P1-01 through AC-P1-09 in `ACCEPTANCE_CRITERIA.md`.
- Baseline counts and scores match the recorded values or the mismatch is
  documented and approved.
- The manifest is sufficient for another agent to reproduce the exact split.
- Shared files are unchanged or changes are approved and recorded.

## 11. Risks

| Risk | Mitigation |
|------|------------|
| Local data root differs from Drive. | State the root and do not generalize. |
| Near-duplicates remain across splits. | Record the limitation; propose D-003 for later approval. |
| The untracked v2 artifact cannot be reproduced exactly. | Record hashes, environment, and any mismatch. |
| Freezing too late lets agents diverge. | Do not start Phases 2–5 until APPROVED. |
| Manifest exposes image paths. | Paths only; never copy image bytes into git. |

## 12. Definition of Done

Phase 1 is done when the baseline is reproduced and frozen, the manifest and
schemas are written, the evidence is linked, and the orchestrator marks the phase
APPROVED. A baseline that merely "looks close" is not done.

# Phase 7 SPEC — Integration and Final Validation

**Phase ID:** P7  
**Status:** REVIEW_REQUIRED  
**Owner:** Agent 7  
**Branch:** `phase/07-integration`  
**Depends on:** Phase 6 APPROVED

## 1. Purpose

Package the selected model as a loadable, traceable artifact and prove that the
existing identify API and Flutter client can consume it without changes.

## 2. Problem statement

A winning validation result is not a deliverable until the artifact loads,
carries the correct feature spec and threshold, serves the existing JSON
contract, and is reproducible. The current v2 joblib is untracked and has no
commit hash, so packaging and provenance are part of the problem.

## 3. Scope

In scope:

- Package the exact Phase 6 selected model.
- Write label map, feature spec, metrics, provenance, and manifest hash.
- Verify model load without the dataset.
- Verify preprocessing/feature parity.
- Verify `GET /api/v1/health`.
- Verify `POST /api/v1/identify` keys and types.
- Verify the app's parser expectations.
- Document final measured performance and limitations.
- Update relevant repo docs and artifact index.

Out of scope:

- New model search or tuning.
- New features or augmentation.
- Changing the app UI or classifier code.
- Overwriting v1/v2 artifacts.
- Changing the API contract.
- Claiming 85% if Phase 6 did not measure it.

## 4. Dependencies

- Phase 6 selection report and official metrics.
- Frozen artifact config, feature spec, threshold, and commit.
- Orchestrator approval to place the candidate artifact.
- Existing API tests and app parser contract.

## 5. Technical requirements

1. Use the exact selected model; do not refit with new settings.
2. If a refit is unavoidable for packaging, use the same config and seed, log it,
   and treat it as a new artifact with its own record.
3. Artifact directory contains model, label map, feature spec, metrics, and
   provenance.
4. Provenance includes commit, config, seed, data root, counts, versions, manifest
   hash, and official test metrics reference.
5. Do not overwrite `ml/artifacts/v1/**` or `ml/artifacts/v2/**`.
6. Do not change the default model preference unless the orchestrator approves a
   recorded decision.
7. Validate with the existing tests and add contract tests where missing.
8. Record whether the app needs any change. Preferred answer: no.
9. Update the final report with measured results, not projections.

## 6. Tasks

See `TASKS.md`. Summary:

- Package the artifact.
- Validate load and parity.
- Run API and app-contract tests.
- Update docs and provenance.
- Write the final report.
- Submit for final approval.

## 7. Expected code changes

Allowed:

- New module/scripts under `ml/experiments/seagrass_ml/integration/`.
- Candidate artifact directory.
- Contract tests.
- Documentation updates in this spec package, `ml/artifacts/README.md`, and
  relevant `docs/` status files.

Not allowed without approval:

- Editing `ml/src/identify.py` default preference.
- Editing `ml/src/serve_identify.py` response keys.
- Editing Flutter code.
- Overwriting baseline artifacts.
- Retuning.

## 8. Testing requirements

- Model loads from a clean process without the dataset.
- Feature vector length matches `feature_spec.json`.
- `identify_bytes` returns a trainable slug and confidence in `[0, 1]`.
- Health endpoint returns the expected model label.
- Identify response contains `success`, `data.slug`, `data.confidence`,
  `data.low_confidence`, and `data.top`.
- App parser keys and types are unchanged.
- Empty, oversized, and unreadable image cases still fail safely.
- Baseline artifact hashes are unchanged.

## 9. Deliverables

- Final candidate artifact set.
- Provenance and manifest reference.
- Contract test results.
- Updated docs:
  - `docs/22-project-status-report.md` (measured final state),
  - `docs/09-ml-pipeline.md` if the selected configuration changes the record,
  - `docs/14-open-questions.md` for decisions,
  - `ml/artifacts/README.md` for the artifact location.
- `ml/specs/seagrass-ml-improvement/reports/FINAL_REPORT.md`.
- Updated `reports/DECISIONS.md` and `reports/EXPERIMENT_LOG.md`.

## 10. Acceptance criteria

- AC-P7-01 through AC-P7-08 in `ACCEPTANCE_CRITERIA.md`.
- Artifact loads and serves.
- API and app contract unchanged.
- Baseline artifacts untouched.
- Final report is honest and traceable.

## 11. Risks

| Risk | Mitigation |
|------|------------|
| Refit changes the model. | Avoid refit; if unavoidable, log and re-measure. |
| Default model preference changes silently. | Require an explicit decision. |
| Artifact depends on local paths. | Load test from a clean process. |
| App receives a new key shape. | Contract tests. |
| Docs drift from metrics. | Final report is generated from metrics files. |
| 85% is still unmet. | State it plainly; do not modify the target. |

## 12. Definition of Done

Phase 7 is done when the approved artifact is packaged, validated against the
existing API and app contract, documented with measured results, and the
orchestrator marks it APPROVED. The final report must be reproducible from the
recorded commit and artifact.


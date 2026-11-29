# Phase 7 TASKS — Integration and Final Validation

**Owner:** Agent 7  
**Branch:** `phase/07-integration`  
**Depends on:** Phase 6 APPROVED  
**Rule:** No retuning and no app change

## Pre-flight

- [x] P7-T01 Read the Phase 6 selection report, official metrics, and decision log.
- [x] P7-T02 Confirm the selected config, feature spec, threshold, and commit.
- [x] P7-T03 Confirm baseline artifact hashes.
- [x] P7-T04 Confirm the app/API contract from
      `app/lib/classify/api_classifier.dart`.

## Packaging

- [x] P7-T05 Create the approved candidate artifact directory.
- [x] P7-T06 Copy the exact selected joblib.
- [x] P7-T07 Write `label_map.json`.
- [x] P7-T08 Write `feature_spec.json`.
- [x] P7-T09 Write `metrics.json`.
- [x] P7-T10 Write `provenance.json` with commit, config, seed, data root,
      counts, versions, and manifest hash.
- [x] P7-T11 Record the official test metrics reference.
- [x] P7-T12 Confirm v1/v2 artifacts are unchanged.

## Validation

- [x] P7-T13 Load the artifact in a clean process without the dataset.
- [x] P7-T14 Verify feature length and indices.
- [x] P7-T15 Run `identify_bytes` on a fixture and verify slug/confidence.
- [x] P7-T16 Run the identify API contract tests.
- [x] P7-T17 Run the health endpoint check.
- [x] P7-T18 Verify empty/oversized/unreadable inputs still fail safely.
- [x] P7-T19 Verify the Flutter parser expectations are unchanged.
- [x] P7-T20 Record whether any app change is required.

## Documentation and report

- [x] P7-T21 Update `reports/EXPERIMENT_LOG.md`.
- [x] P7-T22 Update `reports/DECISIONS.md` for the final artifact and default
      preference decision.
- [x] P7-T23 Update `docs/22-project-status-report.md` with measured final state.
- [x] P7-T24 Update `docs/09-ml-pipeline.md` if the selected config changes it.
- [x] P7-T25 Update `docs/14-open-questions.md` with decisions.
- [x] P7-T26 Update `ml/artifacts/README.md` with the artifact location.
- [x] P7-T27 Write `reports/FINAL_REPORT.md` from metrics files.
- [x] P7-T28 State 85% as met or unmet for raw and accepted results.
- [x] P7-T29 List limitations and unresolved conflicts.
- [x] P7-T30 Submit the handoff template.
- [ ] P7-T31 Orchestrator final review and status decision.

## Exit checklist

- [x] AC-P7-01 through AC-P7-08 are evidenced.
- [x] No retuning occurred.
- [x] No app code changed.
- [x] Baselines are intact.
- [x] Final report matches the measured metrics.


# Phase 6 SPEC — Evaluation and Selection

**Phase ID:** P6  
**Status:** APPROVED — 19 Nov 2026 (D-019); official test scored once  
**Owner:** Agent 6  
**Branch:** `phase/06-evaluation`  
**Depends on:** Phases 2–5 APPROVED or explicitly waived by the orchestrator

## 0. Result

- Approved candidates compared: `P2-C1_control_none`, `P3-A2_current`,
  `P4-F0_v3_control`, `P5-S0_control_rbf_C100_g0.01_none`.
- All four are validation-equivalent controls: accuracy `0.538776`, macro F1
  `0.474437`, gap `0.525563`; no improvement.
- Selected by tie-break: `P5-S0_control_rbf_C100_g0.01_none`; freeze SHA-256
  `461187652363f354e85762684775ccc15b470d6f7376287473cd179abe3770f4`.
- Official test scored once under D-018 (`245` rows loaded and scored): raw
  accuracy `0.493878`, raw macro F1 `0.405690`; accepted accuracy `0.600000` at
  coverage `0.591837` (`145` accepted). The 85% line is UNMET for raw, accepted,
  and accepted with coverage >=30%.
- Feature parity on validation rows passed (`245` rows, max abs diff `0.0`)
  before test access. No model, feature, threshold, split, or label change
  followed test access.
- Evidence: `reports/PHASE_6_SELECTION.md`;
  `ml/artifacts/candidates/phase-06/`;
  `ml/artifacts/candidates/phase-06/official_test/`.

## 1. Purpose

Compare approved phase winners on validation, select one final configuration,
and measure the frozen test split once. Phase 6 is the only phase authorized to
use test results for the final claim.

## 2. Problem statement

Four experiment streams may produce different winners: imbalance, augmentation,
features, and SVM. Their scores are not directly comparable unless they use the
same frozen manifest, feature contract, and metrics. The project needs one
defensible selection and an honest generalization report.

## 3. Scope

In scope:

- Normalize and compare approved candidates.
- Validation macro F1 and accuracy comparison.
- Per-class metrics and confusion analysis.
- Error slices by class, support, and confidence.
- Multi-seed or repeated-run stability check if declared in advance.
- Selection using validation only.
- One official test evaluation of the selected configuration.
- Final metrics and selection report.

Out of scope:

- New model search.
- New feature or augmentation development.
- Post-test tuning.
- Changing the split or labels.
- Rewriting candidate results.
- App/API changes.

## 4. Dependencies

- Phase 1 manifest and schemas.
- Approved Phase 2–5 winners with run records.
- Orchestrator authorization for test access.
- Frozen feature spec and SVM config for the selected candidate.

## 5. Technical requirements

1. Compare candidates on the same validation manifest.
2. Normalize metrics schema before comparison.
3. Rank by validation macro F1; use documented tie-breaks.
4. Report per-class support and confusion matrices.
5. Select one configuration and freeze it before test access.
6. Run the official test evaluation once.
7. Report raw accuracy, macro F1, per-class results, threshold, and coverage.
8. State 85% status explicitly.
9. Do not change the model after seeing test results.
10. Record test access time, operator, config, and commit.

## 6. Tasks

See `TASKS.md`. Summary:

- Validate candidate evidence.
- Build the comparison table.
- Analyze confusion and weak classes.
- Select and freeze.
- Score test once.
- Write the selection report and recommendation for Phase 7.

## 7. Expected code changes

Allowed:

- New comparison module under `ml/experiments/seagrass_ml/evaluation/`.
- Report-generation scripts.
- Tests for ranking and metric normalization.
- Phase report and experiment-log entries.

Not allowed:

- Editing candidate code to improve scores.
- Editing shared pipeline files.
- Editing baseline artifacts.
- Re-running candidates with changed configs.

## 8. Testing requirements

- Metric normalization produces identical values from the same record.
- Ranking is deterministic and matches the stated rule.
- The selected config is frozen and hashed before test access.
- The official test run uses the frozen manifest and config.
- No candidate is silently omitted.
- Report values match the metrics files.

## 9. Deliverables

- Candidate comparison table.
- Confusion and per-class analysis.
- Selection decision with justification.
- Official test metrics.
- `reports/PHASE_6_SELECTION.md`.
- Recommendation and constraints for Phase 7.

## 10. Acceptance criteria

- AC-P6-01 through AC-P6-07 in `ACCEPTANCE_CRITERIA.md`.
- Selection is validation-based.
- Test is scored once.
- Raw and accepted-photo results are separate.
- 85% is met or unmet, with evidence.

## 11. Risks

| Risk | Mitigation |
|------|------------|
| Candidates used different manifests/features. | Reject non-comparable candidates. |
| Validation winner is unstable. | Report top-candidate stability; prefer simpler config on ties. |
| Test access leaks into later decisions. | Freeze config before access; record the access. |
| Small classes dominate the conclusion. | Report support; avoid overclaiming. |
| 85% is not met. | Report honestly; do not lower the target. |

## 12. Definition of Done

The phase is done when one configuration is selected on validation, the official
test result is measured once, the report is complete, and the orchestrator marks
it APPROVED. No further model changes are allowed after that without a new,
untouched evaluation.

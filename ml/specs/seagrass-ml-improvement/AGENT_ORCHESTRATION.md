# Agent Orchestration — Seagrass SVM Improvement

**Document ID:** ORCH-001  
**Status:** APPROVED — 18 Nov 2026  
**Prepared:** 18 Nov 2026

## 1. Authority model

The **orchestrator** is the only role authorized to:

- approve changes to shared ML contracts;
- approve a phase;
- merge experiment branches;
- authorize test-set access;
- update the baseline or production artifact;
- rewrite requirements.

Agents may propose. They may not self-approve.

## 2. Agent responsibilities

| Role | Phase | Responsibility | Branch |
|------|-------|----------------|--------|
| Orchestrator | All | Specs, dependencies, reviews, merges, decisions, gatekeeping | `main` / integration |
| Agent 1 | 1 | Baseline reproduction, manifest, schemas, freeze | `phase/01-baseline` |
| Agent 2 | 2 | Class-imbalance experiments | `exp/02-imbalance` |
| Agent 3 | 3 | Augmentation experiments | `exp/03-augmentation` |
| Agent 4 | 4 | Feature engineering experiments | `exp/04-feature-engineering` |
| Agent 5 | 5 | SVM optimization experiments | `exp/05-svm-optimization` |
| Agent 6 | 6 | Evaluation and selection | `phase/06-evaluation` |
| Agent 7 | 7 | Integration and final validation | `phase/07-integration` |

Agent 6 and Agent 7 must be independent reviewers of the agents' claims. They do
not invent new models during evaluation or integration.

## 3. Required reading before any work

Every agent reads, in order:

1. `ml/specs/seagrass-ml-improvement/PRD.md`
2. `TECHNICAL_SPEC.md`
3. `ARCHITECTURE.md`
4. `EXPERIMENT_PROTOCOL.md`
5. `IMPLEMENTATION_PLAN.md`
6. `ACCEPTANCE_CRITERIA.md`
7. `AGENT_ORCHESTRATION.md`
8. Its phase `SPEC.md` and `TASKS.md`
9. Relevant existing code in `ml/src/`, artifacts, and `docs/09-ml-pipeline.md`

An agent that has not inspected the relevant code must not claim readiness.

## 4. Inputs and outputs

### Inputs per phase

- Approved specs.
- Frozen manifest and baseline record.
- Phase spec and task list.
- Current shared code and artifacts.
- Orchestrator assignment with branch and scope.

### Outputs per phase

Every agent returns:

```text
1. Implementation summary
2. Files added/modified (paths)
3. Tests executed (command + result)
4. Experiment results (validation first)
5. Known limitations
6. Acceptance criteria status
7. Recommended next action
8. Requested decisions or shared-contract changes
```

No output may claim a task complete without evidence.

## 5. Dependencies and parallel rules

- Phase 1 is sequential and blocking.
- Phases 2–5 may run in parallel **only after** Phase 1 is APPROVED.
- Parallel agents share the frozen manifest, metrics schema, and run-record schema.
- Parallel agents must not edit shared files or each other's directories.
- Phase 6 waits for all phase winners or approved waivers.
- Phase 7 waits for Phase 6 approval.
- If two experiments conflict, the orchestrator decides; agents do not merge.

## 6. File ownership

| Path | Owner |
|------|-------|
| `ml/src/**` | Orchestrator |
| `ml/artifacts/v1/**`, `ml/artifacts/v2/**` | Orchestrator |
| `ml/specs/seagrass-ml-improvement/**` | Orchestrator |
| `ml/experiments/seagrass_ml/imbalance/**` | Agent 2 |
| `ml/experiments/seagrass_ml/augmentation/**` | Agent 3 |
| `ml/experiments/seagrass_ml/features/**` | Agent 4 |
| `ml/experiments/seagrass_ml/svm/**` | Agent 5 |
| `ml/experiments/seagrass_ml/evaluation/**` | Agent 6 |
| `ml/experiments/seagrass_ml/integration/**` | Agent 7 |
| `reports/**` | Orchestrator (agents propose entries) |

An agent needing a change outside its ownership must submit a request. The
orchestrator makes the change and announces it to all affected agents.

## 7. Review procedure

For every phase:

1. Agent declares work ready for review.
2. Orchestrator checks tasks, evidence, protocol compliance, and file ownership.
3. Orchestrator checks that no shared file changed without approval.
4. Orchestrator checks that no test data was used for tuning.
5. Orchestrator accepts, rejects, or requests revision.
6. The status is updated and the decision is logged.
7. Only then may dependent phases start.

Review is not a rubber stamp. A missing run record or unexplained score is a
rejection.

## 8. Status and gates

| Status | Meaning |
|--------|---------|
| NOT_STARTED | No work. |
| IN_PROGRESS | Assigned and working. |
| BLOCKED | Cannot proceed; blocker recorded. |
| REVIEW_REQUIRED | Deliverables submitted. |
| APPROVED | Accepted; dependents may proceed. |
| COMPLETED | Merged, documented, and closed. |

Gate rules:

- Gate 1: specs approved → Phase 1 may start.
- Gate 2: Phase 1 APPROVED → Phases 2–5 may start.
- Gate 3: Phases 2–5 REVIEW_REQUIRED/APPROVED or waived → Phase 6 may start.
- Gate 4: Phase 6 APPROVED → Phase 7 may start.
- Gate 5: Phase 7 APPROVED → final report and program close.

## 9. Failure handling

If an agent fails or is blocked:

1. Identify the failure and its scope.
2. Preserve working changes on the branch.
3. Record the issue in `reports/EXPERIMENT_LOG.md`.
4. Assign a corrective task with an owner.
5. Re-run the failed check.
6. Do not silently skip the task.
7. Do not mark the phase APPROVED while a required criterion is unmet.

If the failure is a protocol violation, the affected results are invalid and
must be re-run from the frozen manifest.

## 10. Integration procedure

1. Orchestrator receives the Phase 6 selection.
2. Agent 7 packages the exact selected model and sidecars.
3. Agent 7 verifies model load and API contract.
4. Agent 7 verifies the app-facing JSON keys.
5. Orchestrator diffs candidate artifacts against baselines.
6. Orchestrator confirms no shared contract or app change was made without approval.
7. Orchestrator approves or rejects.
8. Final report is written.

No new hyperparameter search is allowed during integration.

## 11. Handoff template

```text
PHASE:
AGENT:
STATUS:
BRANCH:
COMMIT:
EXPERIMENTS COMPLETED:
WINNER / NO IMPROVEMENT:
VALIDATION METRICS:
TEST METRICS (if authorized):
FILES ADDED / MODIFIED:
TESTS RUN:
EVIDENCE PATHS:
ACCEPTANCE CRITERIA MET:
ACCEPTANCE CRITERIA UNMET:
KNOWN LIMITATIONS:
DECISIONS REQUESTED:
RECOMMENDED NEXT ACTION:
```

## 12. Prohibited agent actions

- Switching classifier.
- Adding species or relabeling data.
- Editing the frozen manifest.
- Augmenting validation/test.
- Reading test results before selection.
- Overwriting baseline artifacts.
- Editing shared files without approval.
- Changing API keys or app code without approval.
- Claiming completion without evidence.
- Reporting unmeasured accuracy.
- Adding dependencies or services without approval.

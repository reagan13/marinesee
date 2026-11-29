# Implementation Plan — Seagrass SVM Improvement

**Document ID:** PLAN-001  
**Status:** APPROVED — 18 Nov 2026  
**Prepared:** 18 Nov 2026  
**Implementation state:** NOT_STARTED

## 1. Sequence

```text
Phase 1  Baseline and reproducibility        (sequential, blocking)
   │
   ├──────────┬──────────┬──────────┐
   ▼          ▼          ▼          ▼
Phase 2    Phase 3    Phase 4    Phase 5     (parallel after gate)
imbalance  augment    features   SVM
   └──────────┴──────────┴──────────┘
                     │
                     ▼
Phase 6  Evaluation and selection            (sequential)
                     │
                     ▼
Phase 7  Integration and final validation    (sequential)
```

## 2. Dependencies

| Phase | Depends on | Can run in parallel with | Gate to enter |
|-------|------------|--------------------------|---------------|
| 1 Baseline | Approved spec package | None | Human approval of specs |
| 2 Imbalance | Phase 1 APPROVED | 3, 4, 5 | Frozen manifest, baseline record, schemas |
| 3 Augmentation | Phase 1 APPROVED | 2, 4, 5 | Same |
| 4 Features | Phase 1 APPROVED | 2, 3, 5 | Same |
| 5 SVM | Phase 1 APPROVED | 2, 3, 4 | Same |
| 6 Evaluation | Phases 2–5 APPROVED or explicitly waived | None | Approved candidate list |
| 7 Integration | Phase 6 APPROVED | None | Selected configuration + official test result |

A phase may be waived only by recorded decision. A failed phase cannot be skipped.

## 3. Milestones

| ID | Milestone | Exit condition |
|----|-----------|----------------|
| M-1 | Spec package approved | Human approval recorded. |
| M-2 | Baseline frozen | Reproduced run, manifest hash, baseline record. |
| M-3 | Experiment layer ready | Config and run-record schemas in place. |
| M-4 | Phase 2–5 winners approved | Each phase has a winner or a documented "no improvement". |
| M-5 | Final selection | Validation-based choice and one official test score. |
| M-6 | Integration verified | Artifact loads, API contract passes, app-facing behavior unchanged. |
| M-7 | Final report | Measured results, limitations, decisions, artifacts, commit. |

## 4. Phase completion conditions

A phase is COMPLETED only when:

1. Its `TASKS.md` items are checked with evidence.
2. Its acceptance criteria in `ACCEPTANCE_CRITERIA.md` are met.
3. The run records and artifacts exist.
4. The orchestrator has reviewed and approved.
5. The experiment log and decision log are updated.
6. No shared contract was changed without approval.

## 5. Parallel execution rules

- Phase 1 must finish first. It freezes the manifest, metrics schema, artifact
  schema, and shared code.
- Phases 2–5 use separate branches and separate experiment directories.
- No two agents edit the same file.
- Shared files in `ml/src/` are read-only to agents 2–5.
- If an agent needs a shared change, it raises a request to the orchestrator; the
  orchestrator makes the change once and notifies all agents.
- Cross-phase comparisons use the same manifest and metrics code.

## 6. Branch and workspace strategy

Proposed:

```text
main
 └─ spec/seagrass-ml-improvement            this package
     └─ phase/01-baseline
         ├─ exp/02-imbalance
         ├─ exp/03-augmentation
         ├─ exp/04-feature-engineering
         └─ exp/05-svm-optimization
             └─ phase/06-evaluation
                 └─ phase/07-integration
```

- Agents work only on their branch.
- The orchestrator merges approved work.
- Branch names and owners are recorded in `reports/EXPERIMENT_LOG.md`.
- Large artifacts are not merged into git; only approved small JSON/MD files are.

## 7. Deliverables by phase

| Phase | Code | Records | Artifacts |
|-------|------|---------|-----------|
| 1 | Baseline runner/config; manifest builder if needed | Baseline record, manifest hash | Frozen baseline copy reference |
| 2 | Imbalance experiment module | Run records | Candidate metrics |
| 3 | Augmentation experiment module | Run records | Candidate metrics |
| 4 | Feature experiment module | Run records | Candidate metrics + feature specs |
| 5 | SVM experiment module | Run records | Candidate metrics |
| 6 | Comparison/selection module | Selection report | Official metrics |
| 7 | Packaging/contract checks | Final report, decisions | Final candidate artifact set |

## 8. Estimated effort

Effort is indicative, not a commitment:

| Phase | Effort band |
|-------|-------------|
| 1 | Small–medium: reproduce, freeze, document |
| 2 | Medium: several controlled runs |
| 3 | Medium–large: augmentation variants are compute-heavy |
| 4 | Large: feature experiments require recomputation |
| 5 | Medium: grid search is cheap; analysis takes time |
| 6 | Medium: comparison, confusion analysis, final score |
| 7 | Small–medium: packaging and contract validation |

## 9. Stop conditions

Stop and escalate if:

- baseline cannot be reproduced;
- the frozen manifest cannot be recreated;
- a phase requires a classifier other than SVM;
- a phase requires relabeling or dataset replacement;
- the app/API contract would break;
- the test split would be exposed before selection;
- the data root cannot supply the approved dataset.

## 10. First action after approval

Execute Phase 1 only. Produce the baseline reproduction and freeze artifacts.
Do not start Phases 2–5 until Phase 1 is APPROVED.

# Seagrass ML Improvement — Specification Package

**Status:** APPROVED — 18 Nov 2026  
**Prepared:** 18 Nov 2026  
**Owner:** Orchestrator (human-approved)  
**Implementation status:** Phase 1 APPROVED (18 Nov 2026); Phase 2 APPROVED (no improvement, 19 Nov 2026); Phase 3 APPROVED (no improvement, 19 Nov 2026); Phase 4 APPROVED (no improvement, 19 Nov 2026 via D-015); Phase 5 APPROVED (no improvement, 19 Nov 2026 via D-016); Phase 6 APPROVED (official test scored once, 19 Nov 2026 via D-018/D-019; 85% UNMET). Phase 7 is REVIEW_REQUIRED: the exact frozen model is packaged in `ml/artifacts/v3/` and validated, with `v2` still the runtime default (`D-020`).

This folder is the engineering contract for improving the existing MarineSee SVM
without switching classifiers, replacing the study, or breaking the app's
identify API.

## Read order

1. `PRD.md` — problem, scope, requirements, success metrics.
2. `TECHNICAL_SPEC.md` — pipeline, data, feature, SVM, artifact contracts.
3. `ARCHITECTURE.md` — components, flows, boundaries.
4. `EXPERIMENT_PROTOCOL.md` — how every experiment is run and judged.
5. `IMPLEMENTATION_PLAN.md` — sequence, dependencies, gates.
6. `ACCEPTANCE_CRITERIA.md` — measurable pass conditions.
7. `AGENT_ORCHESTRATION.md` — agent roles, ownership, approval.
8. `phases/phase-0X-*/SPEC.md` and `TASKS.md` — the assigned work.
9. `reports/` — live experiment log, decision log, final report template.

## Repository source of truth

Existing code and artifacts remain the implementation source of truth:

- Pipeline rules: `docs/09-ml-pipeline.md`
- Species list: `docs/11-species.md`
- Status snapshot: `docs/22-project-status-report.md`
- Dataset pointer: `data/README.md`
- Code: `ml/src/`
- Artifacts: `ml/artifacts/`

If this package contradicts the repository, record a decision in
`reports/DECISIONS.md`. Do not silently reconcile.

## Approval gate

The package is approved. Phase 1 is APPROVED (18 Nov 2026); Phase 2 is APPROVED
(no improvement, 19 Nov 2026); Phase 3 is APPROVED (no improvement, 19 Nov 2026);
Phase 4 is APPROVED (no improvement, 19 Nov 2026 via D-015). Phase 5 is APPROVED
(no improvement, 19 Nov 2026 via D-016). Phase 6 is APPROVED (D-019): the four
approved winners were compared on validation, `P5-S0_control_rbf_C100_g0.01_none`
was selected by tie-break, the configuration was frozen (D-017), and the frozen
test split was scored once under D-018. Official test raw accuracy is `0.493878`
and accepted accuracy is `0.600000` at `0.591837` coverage; the 85% line is UNMET.
Phase 7 is REVIEW_REQUIRED: the exact frozen model is packaged in
`ml/artifacts/v3/` and validated, with `v2` still the runtime default (`D-020`).
Agents must not modify shared ML contracts or production artifacts without
orchestrator approval.

## Hard constraints repeated here

- SVM only. No CNN, YOLO, or second classifier.
- Nine study species; eight trainable classes. *Thalassia hemprichii* remains held out.
- No raw images, augmented copies, or credentials in git.
- Validation and test data are never augmented.
- The test split is scored once per approved experiment batch, never for tuning.
- The 85% target is a measured objective, not a guarantee.

PHASE: Phase 2 — Class Imbalance
AGENT: Agent 2
STATUS: APPROVED (orchestrator, 2026-11-19)
BRANCH: main
COMMIT: 4189a49a41b99ce345230cfa720020f7aa4654d8
EXPERIMENTS COMPLETED: C1_control_none, C2_balanced, C3_weight_sqrt, C4_sampling, C5_targeted_aug
WINNER / NO IMPROVEMENT: C1_control_none — no improvement (winner does not beat control by +0.005)
VALIDATION METRICS: winner val accuracy 0.5387755102, val macro F1 0.4744374965, Δ vs control +0.0000000000
TEST METRICS (if authorized): none — test locked (D-011/D-012)
FILES ADDED / MODIFIED: ml/experiments/seagrass_ml/imbalance/**, ml/artifacts/candidates/phase-02/**, ml/specs/seagrass-ml-improvement/reports/PHASE_2_IMBALANCE.md
TESTS RUN: --self-test; schema validation; determinism full rerun; phase2_checks.json
EVIDENCE PATHS: ml/artifacts/candidates/phase-02/comparison.json, phase2_checks.json, conditions/*/run_record.json
ACCEPTANCE CRITERIA MET: AC-P2-01, AC-P2-02, AC-P2-03, AC-P2-04, AC-P2-05, AC-P2-06, AC-P2-07
ACCEPTANCE CRITERIA UNMET: none
KNOWN LIMITATIONS: validation-only; halophila_minor support 3; D-003 near-duplicate risk; D-004 local root; D-008 threshold OPEN
DECISIONS REQUESTED: D-008 materiality threshold remains OPEN; D-012 phase-scoped schema accepted by orchestrator.
RECOMMENDED NEXT ACTION: Phase 2 approved; no imbalance treatment promoted; await explicit authorization before Phase 3.

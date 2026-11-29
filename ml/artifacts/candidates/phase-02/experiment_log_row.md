# Proposed EXPERIMENT_LOG.md rows (applied 2026-11-19)

| Experiment ID | Phase | Owner | Date | Commit | Changed factor | Val macro F1 | Val acc | Test (if authorized) | Status | Record |
|---|---|---|---|---|---|---:|---:|---|---|---|
| P2-C1_control_none | 2 | Agent 2 | 2026-11-18 | `4189a49a41b99ce345230cfa720020f7aa4654d8` | none (control: base augmentation, class_weight=None) | 0.474437 | 0.538776 | n/a — locked (D-011/D-012) | APPROVED | `ml/artifacts/candidates/phase-02/conditions/C1_control_none/run_record.json` |
| P2-C2_balanced | 2 | Agent 2 | 2026-11-18 | `4189a49a41b99ce345230cfa720020f7aa4654d8` | class_weight="balanced" (Phase 1 reference) | 0.474437 | 0.538776 | n/a — locked (D-011/D-012) | APPROVED | `ml/artifacts/candidates/phase-02/conditions/C2_balanced/run_record.json` |
| P2-C3_weight_sqrt | 2 | Agent 2 | 2026-11-18 | `4189a49a41b99ce345230cfa720020f7aa4654d8` | class weights w_c = N/(K*sqrt(n_c)) normalized to mean 1.0 | 0.474437 | 0.538776 | n/a — locked (D-011/D-012) | APPROVED | `ml/artifacts/candidates/phase-02/conditions/C3_weight_sqrt/run_record.json` |
| P2-C4_sampling | 2 | Agent 2 | 2026-11-18 | `4189a49a41b99ce345230cfa720020f7aa4654d8` | train-only deterministic resampling to 200 per class | 0.424962 | 0.477551 | n/a — locked (D-011/D-012) | APPROVED | `ml/artifacts/candidates/phase-02/conditions/C4_sampling/run_record.json` |
| P2-C5_targeted_aug | 2 | Agent 2 | 2026-11-18 | `4189a49a41b99ce345230cfa720020f7aa4654d8` | targeted train-only augmentation to 300 items for weak classes | 0.461707 | 0.530612 | n/a — locked (D-011/D-012) | APPROVED | `ml/artifacts/candidates/phase-02/conditions/C5_targeted_aug/run_record.json` |

Winner: `C1_control_none`; recommendation: no improvement (winner does not beat control by +0.005) (D-008 OPEN, +0.005).

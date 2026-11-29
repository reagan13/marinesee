# Artifacts

Drop exported `label_map.json`, `feature_spec.json`, and `metrics.json` here when a run is accepted.

## Phase 7 integration artifact

`v3/` packages the approved Phase 6 model without changing the runtime default:

- `svm_seagrass_v3.joblib` — exact frozen model, SHA-256
  `a38aa57811f16484aa0dafb7bb7dae75e83a4236196b7a13e1c033d58ab58f7c`.
- `feature_spec.json`, `label_map.json`, `threshold.json` — copied from the
  Phase 6 freeze.
- `metrics.json`, `provenance.json`, `artifact_manifest.json`, `checks.json`,
  `run_summary.json` — measured results and validation evidence.

`ml/src/identify.py` still prefers `v2`; `v1`/`v2` are unchanged. See
`reports/PHASE_7_INTEGRATION.md` and decision `D-020`.

Each inventory, preprocess, and SVM run also appends `run_log.jsonl` and rebuilds `run_log.md`. The full F1 table for that run is `runs/<id>-svm/record.md` plus `scores.csv`. Plot images stay beside that folder and are gitignored with the other png files.

Model binaries (`*.joblib`, `*.onnx`, …) are gitignored, except the locked `v1/svm_seagrass_v1.joblib`. Keep a Drive copy of other runs and, if needed, a release note with the Drive link and the git commit that produced them.

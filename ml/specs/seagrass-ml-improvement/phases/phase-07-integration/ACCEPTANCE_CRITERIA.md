# Phase 7 Acceptance Criteria — Integration and Final Validation

**Phase ID:** P7  
**Status:** REVIEW_REQUIRED  
**Owner:** Agent 7  
**Depends on:** Phase 6 APPROVED

| ID | Criterion | Status | Evidence |
|----|-----------|--------|----------|
| AC-P7-01 | The exact Phase 6 selected model is packaged without refit or retune. | MET | `ml/artifacts/v3/svm_seagrass_v3.joblib` SHA-256 `a38aa57811f16484aa0dafb7bb7dae75e83a4236196b7a13e1c033d58ab58f7c` matches the frozen source. |
| AC-P7-02 | The artifact contains model, label map, feature spec, metrics, threshold, provenance, and manifest hashes. | MET | `ml/artifacts/v3/`; `artifact_manifest.json`, `provenance.json`, `metrics.json`. |
| AC-P7-03 | The model loads from a clean process without the dataset. | MET | `clean_process_load` PASS; `n_features_in_=156`; `checks.json`. |
| AC-P7-04 | Feature length, label map, and probability output match the frozen contract. | MET | Feature length `156`; eight labels; probability sum `1.0`; `checks.json`. |
| AC-P7-05 | Existing identify and health contracts still work. | MET | `identify_payload` returns `success`, `data.slug`, `confidence`, `low_confidence`, `top`; health reports `svm_v2`. |
| AC-P7-06 | Empty, oversized, and unreadable inputs still fail safely. | MET | Return codes `400`, `413`, `400`; `checks.json`. |
| AC-P7-07 | The Flutter parser and app code need no change. | MET | `app_parser_contract` PASS; no app code changed. |
| AC-P7-08 | v1/v2 artifacts are untouched and the 85% claim is honest. | MET | `baseline_artifacts_unchanged` PASS; raw and accepted 85% both stated UNMET. |

## Exit

Phase 7 is submitted for final review. Orchestrator approval is still pending.
No retuning, no second official test run, no app change, and no default-model
change occurred.

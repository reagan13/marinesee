# Phase 1 Baseline Report

**Phase:** 1 — Baseline and Reproducibility  
**Status:** APPROVED (orchestrator) — 18 Nov 2026  
**Owner:** Agent 1  
**Date:** 2026-11-18  
**Commit:** 4189a49a41b99ce345230cfa720020f7aa4654d8 (branch `main`)

## Summary
The curated baseline was reproduced with shared `ml/src` functions from a Phase 1
runner that writes only to `ml/artifacts/candidates/phase-01/`. The frozen model,
split, features, augmentation, labels and metrics are unchanged. Metadata defects
were repaired without retraining (`metadata_repair.json`). Test metrics are labeled
**authorized baseline reproduction (D-010)** and are evidence-only; test remains
locked for Phases 2–5 and was never used for selection. D-010 was recorded by the
orchestrator in `DECISIONS.md`; no new decision is requested here.

## Environment and data root (generated from provenance.json)
- Python: 3.12.10
- Platform: Windows-11-10.0.26300-SP0
- Key packages: numpy 2.5.4, sklearn 1.9.1, skimage 0.26.0, scipy 1.18.1, PIL 12.3.0, joblib 1.6.0, tqdm 4.70.1
- Data root: `D:\pepot\marinesee\assets\species\Seagrass`
- Seed/split: 42, stratified 70/15/15, max_per_class 400, variant `all`
- Timestamps (UTC): started 2026-11-18T14:42:04Z; finished/recorded 2026-11-18T14:57:42Z

Metadata-only repair (model/metrics unchanged): `metadata_repair.json` — n_train_real 8 → 1142, recorded_at 2026-11-18T14:37:42Z → 2026-11-18T14:57:42Z, model SHA-256 `268db1ebf5311568ab854c14efb0f26b631443215fa628d5c8f9e35db6ae8008`, metric fingerprint `c2b36aa3536594bdb61727444a46b59a7b6887687b113e2c68b59b5af4fd13b6`.

Evidence: `provenance.json`, `run_record.json`, `reproduction_summary.json`, `metadata_repair.json`

## Manifest and key counts
- Manifest: `split_manifest.json` — `manifest_sha256` `6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8`
- Path-independent `split_fingerprint`: `54502bc7fa7bac17ad75086fa685477cab1cd1489d36946451ea473f741127cf`
- Determinism: PASS — two builds, hash1 `6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8`, hash2 `6c073420a9f086e56c3df2e31a9cf8262129ef821135a240f474e32360a3eba8`, files_same PASS, counts_same PASS, matches_saved_manifest PASS
- Counts: listed **2175**, kept **2058**, skipped **117**, after cap **1632**, train **1142** real + 1667 augmented, val **245**, test **245**
- Habitat waived slugs: none
- Manifest vs shared `select_leaf_frames` selection: PASS
- Count consistency (all six invariants): PASS

Evidence: `split_manifest.json`, `manifest_sha256.txt`, `phase1_checks_manifest.json`

## Baseline reproduction results
Reference: `ml/artifacts/v2/metrics.json` and `ml/artifacts/runs/20261106T172238348Z-svm/record.md` (control `BASE-20261106`).
Full field-by-field comparison with absolute deltas: `baseline_comparison.json` (all_pass PASS).

| Field | Reference | Reproduced | Abs delta | Result |
|---|---:|---:|---:|---|
| listed | 2175 | 2175 | 0 | PASS |
| kept | 2058 | 2058 | 0 | PASS |
| skipped | 117 | 117 | 0 | PASS |
| after_cap | 1632 | 1632 | 0 | PASS |
| train_real | 1142 | 1142 | 0 | PASS |
| train_augmented | 1667 | 1667 | 0 | PASS |
| val | 245 | 245 | 0 | PASS |
| test | 245 | 245 | 0 | PASS |
| val_accuracy | 0.5387755102 | 0.5387755102 | 0 | PASS |
| val_macro_f1 | 0.4744374965 | 0.4744374965 | 0 | PASS |
| test_accuracy | 0.493877551 | 0.493877551 | 0 | PASS |
| test_macro_f1 | 0.4056895666 | 0.4056895666 | 0 | PASS |
| threshold | 0.44 | 0.44 | 0 | PASS |
| val_accepted_accuracy | 0.6549295775 | 0.6549295775 | 0 | PASS |
| val_accepted_coverage | 0.5795918367 | 0.5795918367 | 0 | PASS |
| test_accepted_accuracy | 0.6 | 0.6 | 0 | PASS |
| test_accepted_coverage | 0.5918367347 | 0.5918367347 | 0 | PASS |
| best_params | {'kernel': 'rbf', 'C': 100.0, 'gamma': 0.01} | {'kernel': 'rbf', 'C': 100.0, 'gamma': 0.01} | n/a | PASS |
| feature_version | v3 | v3 | n/a | PASS |

Test access: `D-010` — authorized baseline reproduction. No tuning used this score.

Evidence: `baseline_comparison.json`, `reproduction_summary.json`, `metrics.json`, `run_record.json`

## Integrity and leakage checks
- Split integrity: **PASS** (1632 selected; 1142/245/245; no file in two splits)
- Exact duplicates across splits: **PASS** (0)
- Hardened schema on real artifacts: **PASS**; schema sample **PASS**
- Negative test `n_train_real=8`: **rejected as expected** (PASS) — `schema_negative_test.json`
- Test authorization check: **PASS** (`D-010`, note: authorized baseline reproduction (D-010); not used for tuning)
- Smoke test (validation image only): **PASS** — `Cymodocea rotundata dataset/inaturalist/108923806_1_inat.jpeg` split `val`, expected `cymodocea_rotundata`, predicted `enhalus_acoroides`, confidence 0.438480681, top-k 3. Single-image disagreement is expected at val accuracy 0.5387755102; pass measures load/score integrity. See `smoke_test.json`.
- Near-duplicate audit (dHash on `load_prepared`, report only): threshold 0 — 1632 audited, **0 groups**, **0 cross-split groups**, 0 items; threshold 8 — **9 groups**, **5 cross-split groups**, 10 items. See `near_duplicate_audit_thr0.json`, `near_duplicate_audit_thr8.json`. No split changed; **D-003 remains open**.

Threshold-8 groups (largest first, truncated list in artifacts):
- size 2, splits ['test', 'train'], labels ['cymodocea_rotundata'], cross_split yes: Cymodocea rotundata dataset/inaturalist/305211954_1_inat.jpg, Cymodocea rotundata dataset/inaturalist/305211954_2_inat.jpg
- size 2, splits ['train', 'val'], labels ['enhalus_acoroides'], cross_split yes: Enhalus acoroides dataset (all)/inaturalist/305510651_1_inat.jpg, Enhalus acoroides dataset (all)/inaturalist/388635752_2_inat.jpg
- size 2, splits ['test', 'val'], labels ['enhalus_acoroides', 'halodule_uninervis'], cross_split yes: Enhalus acoroides dataset (all)/inaturalist/330846955_1_inat.jpg, Halodule uninervis dataset (all)/inaturalist/19727455_2_inat.jpg
- size 2, splits ['test', 'train'], labels ['halodule_uninervis'], cross_split yes: Halodule uninervis dataset (all)/inaturalist/3333842_3_inat.jpg, Halodule uninervis dataset (all)/inaturalist/3333842_4_inat.jpg
- size 2, splits ['train', 'val'], labels ['syringodium_isoetifolium'], cross_split yes: Syringodium isoetifolium dataset (all)/inaturalist/66131775_1_inat.jpeg, Syringodium isoetifolium dataset (all)/inaturalist/66131775_2_inat.jpeg
- size 2, splits ['train'], labels ['enhalus_acoroides'], cross_split no: Enhalus acoroides dataset (all)/inaturalist/25045116_1_inat.jpg, Enhalus acoroides dataset (all)/inaturalist/25045116_2_inat.jpg
- size 2, splits ['train'], labels ['halodule_uninervis'], cross_split no: Halodule uninervis dataset (all)/inaturalist/3333842_1_inat.jpg, Halodule uninervis dataset (all)/inaturalist/3333842_2_inat.jpg
- size 2, splits ['train'], labels ['halophila_ovalis'], cross_split no: Halophila ovalis dataset (all)/inaturalist/160874731_1_inat.jpg, Halophila ovalis dataset (all)/inaturalist/160874731_2_inat.jpg
- size 2, splits ['train'], labels ['syringodium_isoetifolium'], cross_split no: Syringodium isoetifolium dataset (all)/inaturalist/318023294_1_inat.jpg, Syringodium isoetifolium dataset (all)/inaturalist/318023294_2_inat.jpg

- Overall `all_pass`: **PASS** (`phase1_checks_manifest.json`)

## Shared-file and artifact protection
- Shared `ml/src` files unchanged during baseline run: **PASS** (`shared_file_hash_check.md`, `shared_file_hashes_before.json`, `shared_file_hashes_after.json`)
- Protected baseline artifacts hashed: **46 files**, all present PASS (`protected_artifact_hashes.json`)
- Protected paths git status/diff transcript: `protected_artifacts_git_check.txt` (v1, v2, runs, run_log.jsonl, run_log.md, root joblib; empty status/diff = unchanged)
- Candidate outputs written only to `ml/artifacts/candidates/phase-01/`; no append to global run logs

## Acceptance criteria (AC-P1-01..09)
| ID | Status | Evidence |
|---|---|---|
| AC-P1-01 | MET | Environment (generated from `provenance.json`), commit/data root/seed/timestamps in `provenance.json`, `run_record.json`, `reproduction_summary.json` |
| AC-P1-02 | MET | `phase1_checks_manifest.json`, `split_manifest.json`, `baseline_comparison.json` |
| AC-P1-03 | MET | Rel paths, file SHA-256, label, split, source folder, decision/QC/cap/waiver, `manifest_sha256` and `split_fingerprint`: `split_manifest.json` |
| AC-P1-04 | MET | Scores/params/counts match reference: `baseline_comparison.json` |
| AC-P1-05 | MET | `protected_artifact_hashes.json`, `protected_artifacts_git_check.txt`, `shared_file_hash_check.md` |
| AC-P1-06 | MET | Typed schemas in `common/schemas/`, semantic checks + negative test: `phase1_checks_manifest.json`, `schema_validation.json`, `schema_negative_test.json` |
| AC-P1-07 | MET | Freeze contract: `TECHNICAL_SPEC.md:189`, `IMPLEMENTATION_PLAN.md:69` (shared `ml/src` is read-only to agents 2–5 after Phase 1 freeze); hash evidence: `shared_file_hash_check.md`, `shared_file_hashes_before.json`, `shared_file_hashes_after.json` |
| AC-P1-08 | MET | D-010 cited; test score is evidence-only, not used for tuning: `run_record.json`, `reproduction_summary.json`, `baseline_comparison.json` |
| AC-P1-09 | MET | Threshold-8 audit exists and no split change was made; 5 cross-split groups reported; D-003 remains open as a separate decision. Evidence: `near_duplicate_audit_thr8.json`, `phase1_checks_manifest.json` |

Approved by the orchestrator on 18 Nov 2026; AC-P1-01..09 are MET. D-003 remains open as a separate decision.

## Risks / limitations
- Local dataset root only; not Drive-full (D-004). *H. pinifolia* local count remains small.
- Threshold-8 near-duplicate audit found 9 groups and 5 cross-split groups; D-003 remains open. Larger thresholds and manual review are still possible.
- Environment differs from the historical run (record has no commit hash); metrics matched exactly here, but other environments may vary slightly.
- Eight-class training scope with *Thalassia hemprichii* held out (D-001).
- sklearn `probability` deprecation warning observed; shared-contract change not made.
- Test split is locked for Phases 2–5; D-010 does not authorize further test scoring before Phase 6.

## Orchestrator log updates (applied 2026-11-18)
**EXPERIMENT_LOG.md (proposed row):** PHASE01-BASE-REPRO-20261118 | Phase 1 | Agent 1 | 2026-11-18 | 4189a49a41b99ce345230cfa720020f7aa4654d8 | none (baseline reproduction/freeze) | val macro F1 0.4744374965, val acc 0.5387755102 | test (authorized baseline reproduction, D-010) acc 0.493877551 / macro F1 0.4056895666, threshold 0.44 | APPROVED | `ml/artifacts/candidates/phase-01/run_record.json`

**DECISIONS.md:** D-010 (one-time Phase 1 baseline-reproduction test access) was recorded by the orchestrator; this revision only cites it. D-001..D-009 remain open as recorded.

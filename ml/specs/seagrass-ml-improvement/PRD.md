# PRD — Seagrass SVM Improvement

**Document ID:** PRD-001  
**Status:** APPROVED — 18 Nov 2026  
**Prepared:** 18 Nov 2026  
**Scope owner:** MarineSee study team  
**Implementation owner:** Multi-agent orchestrator

## 1. Problem statement

MarineSee identifies seagrass from a phone photo with an SVM over handcrafted
color, texture, and shape features. The current model memorizes the training
split and does not generalize: training accuracy is 100%, validation accuracy is
53.9%, and held-out test accuracy is 49.4% (macro F1 40.6%). The study target is
at least 85% held-out test accuracy.

The engineering problem is therefore **generalization**, not training fit. The
project must improve validation and test performance while preserving the SVM,
the handcrafted-feature methodology, the existing dataset labels, and the app's
inference contract.

## 2. Existing system limitations

| ID | Limitation | Evidence |
|----|------------|----------|
| L-001 | Severe overfitting; train/test gap is about 50 accuracy points. | Run `20261106T172238348Z-svm`; `docs/22-project-status-report.md` |
| L-002 | Eight trainable classes; *Thalassia hemprichii* is held out of training. | `ml/src/dataset_contract.py:21-30` |
| L-003 | Local dataset is not the Drive total; *H. pinifolia* is 85 local vs 876 on Drive. | `ml/artifacts/inventory.md:47` |
| L-004 | Small classes have very few test photos (`halophila_minor` support = 4), so per-class claims are unstable. | `ml/artifacts/runs/20261106T172238348Z-svm/record.md:104-108` |
| L-005 | Exact-byte dedup exists, but near-duplicate photos from the same plant or burst can still cross splits. | `ml/src/select_frames.py:33-48`; risk R-002 |
| L-006 | The current best artifact (`ml/artifacts/v2`) is not tracked in git; only v1 is tracked. | `.gitignore:32-33`; `ml/artifacts/README.md` |
| L-007 | Artifact records do not include a git commit hash. | `docs/22-project-status-report.md:117` |
| L-008 | Baseline numbers are laptop-local, not the full Drive dataset. | `docs/09-ml-pipeline.md:33` |

## 3. Objectives

| ID | Objective | Measure |
|----|-----------|---------|
| O-001 | Reproduce the recorded baseline exactly enough to trust comparisons. | Same split, features, hyperparameters, and scores within documented tolerance. |
| O-002 | Improve validation macro F1 over the baseline (0.4744). | ≥ 0.55 is the phase gate; higher is better. |
| O-003 | Improve held-out test accuracy toward the study line. | Measured once on the frozen test split; 85% is the target, not guaranteed. |
| O-004 | Determine whether class imbalance treatment helps generalization. | Controlled comparison on validation. |
| O-005 | Determine whether augmentation choices help or hurt. | Controlled comparison on validation. |
| O-006 | Determine whether feature engineering improves separability. | Controlled comparison on validation. |
| O-007 | Determine whether SVM configuration changes improve generalization. | Validation-only search. |
| O-008 | Integrate the best approved configuration without breaking inference. | API and app contract unchanged; artifact loads and serves. |
| O-009 | Make the final result reproducible and auditable. | Seeds, versions, commands, manifests, and commit hash recorded. |

## 4. Scope

### In scope

- Baseline reproduction and freeze.
- Class-imbalance experiments: class weights, controlled sampling, targeted augmentation.
- Train-only augmentation experiments.
- Feature-group ablation, morphology descriptors, segmentation improvements, feature selection, dimensionality reduction.
- SVM kernel, `C`, `gamma`, regularization, and class-weight configurations.
- Validation-based model selection.
- One-time final test evaluation after selection.
- Artifact packaging, model-load validation, API compatibility validation.
- Experiment logging and decision records.

### Non-goals

- CNN, YOLO, deep learning, transfer learning, or a second classifier.
- Adding or removing study species.
- Manual relabeling or dataset replacement as a default activity.
- Adding a ninth trained class without an approved Thalassia audit.
- Changing app UI, 3D assets, evaluation questionnaire, or product scope.
- On-device model export during this initiative.
- Promising 85% before it is measured.

## 5. Research constraints

| ID | Constraint | Source |
|----|------------|--------|
| RC-001 | SVM remains the classifier. | `docs/09-ml-pipeline.md:5-17` |
| RC-002 | Nine study species; eight trainable classes. | `docs/11-species.md:7-25` |
| RC-003 | Handcrafted color, texture, and shape features. | `docs/09-ml-pipeline.md:52-60` |
| RC-004 | 70/15/15 train/validation/test split, seed 42. | `docs/09-ml-pipeline.md:26`; `ml/src/dataset_contract.py:33-34` |
| RC-005 | 256×256 RGB input with shared plant-crop preprocessing. | `docs/09-ml-pipeline.md:42`; `ml/src/preprocess.py:133-139` |
| RC-006 | 85% held-out test accuracy is the study line. | `docs/09-ml-pipeline.md:67` |
| RC-007 | Raw images and augmented copies never enter git. | `AGENTS.md`; `data/README.md` |
| RC-008 | Validation/test data are never augmented. | `docs/09-ml-pipeline.md:46` |
| RC-009 | Test data is never used for tuning. | `ml/src/tune_svm.py:1-5` |
| RC-010 | Inference must use the same preprocess and features as training. | `ml/src/identify.py:130-136` |

## 6. Functional requirements

| ID | Requirement |
|----|-------------|
| FR-001 | The project shall freeze the current baseline configuration and scores before any experiment. |
| FR-002 | The project shall reproduce the baseline from a clean checkout using documented commands. |
| FR-003 | Every experiment shall use the frozen split manifest or the frozen split function and seed. |
| FR-004 | Every experiment shall record its config, command, code commit, seeds, and metrics. |
| FR-005 | Imbalance experiments shall compare at least: no treatment, `class_weight="balanced"`, controlled sampling, and targeted train-only augmentation. |
| FR-006 | Augmentation experiments shall compare at least: none, current curated augmentation, geometric-only, photometric-only, and combined. |
| FR-007 | Feature experiments shall include group ablations for color, GLCM texture, and shape, plus at least one morphology/segmentation or selection/reduction candidate. |
| FR-008 | SVM experiments shall search kernels, `C`, `gamma`, and class-weight configurations on validation only. |
| FR-009 | Selection shall use validation macro F1 as the primary metric, with documented tie-breaks. |
| FR-010 | The frozen test split shall be scored once per approved experiment batch after selection. |
| FR-011 | The final integration shall preserve the `POST /api/v1/identify` request and response contract. |
| FR-012 | The final artifact shall include model, label map, feature spec, metrics, and provenance metadata. |
| FR-013 | The orchestrator shall approve each phase before dependent phases start. |
| FR-014 | Reports shall separate raw test accuracy from accepted-photo accuracy at the frozen threshold. |
| FR-015 | Any change to shared ML contracts shall require a recorded decision and orchestrator approval. |

## 7. Non-functional requirements

| ID | Requirement |
|----|-------------|
| NFR-001 | Reproducibility: a cold run with the recorded environment and seed reproduces the same split and metrics within documented tolerance. |
| NFR-002 | Traceability: every reported number maps to a run record and artifact. |
| NFR-003 | Integrity: no validation/test augmentation, no test-guided tuning, no duplicate leakage across splits. |
| NFR-004 | Storage discipline: no images or credentials in git; bulky artifacts have a documented recovery source. |
| NFR-005 | Maintainability: one concern per file; shared pipeline modules are changed only by approved contract changes. |
| NFR-006 | Compatibility: Python 3.12 local environment; dependencies pinned by `ml/requirements.txt` ranges. |
| NFR-007 | Runtime: each experiment completes on the available local CPU or a standard Colab session. |
| NFR-008 | Observability: run logs capture seed, versions, data root, counts, metrics, and caveats. |
| NFR-009 | Safety: the existing production/locked artifact remains in place until final approval. |

## 8. ML requirements

| ID | Requirement |
|----|-------------|
| ML-001 | The classifier is `StandardScaler` + SVM (`SVC`). |
| ML-002 | Training uses exactly `TRAINABLE_SPECIES` (eight slugs) and preserves `HELD_OUT_SPECIES`. |
| ML-003 | Features are computed by the shared `extract_vector` path; train and inference versions must match. |
| ML-004 | The split is stratified 70/15/15 with seed 42 unless an approved decision changes it. |
| ML-005 | Validation macro F1 is the selection metric. |
| ML-006 | Test is read only after selection and only for final reporting. |
| ML-007 | The 85% target applies to raw held-out test accuracy and, separately, to the accepted-photo claim. |
| ML-008 | Accepted-photo accuracy must report its threshold and coverage. |
| ML-009 | Augmentation is train-only and applied after the split. |
| ML-010 | Hyperparameters are selected on validation only. |
| ML-011 | The baseline artifact and record are never overwritten. |
| ML-012 | Random seed 42 is the default; any change is recorded and justified. |
| ML-013 | Augmented copies of one source image must never appear in validation or test. |
| ML-014 | Near-duplicate handling must be assessed before claims of generalization are made. |

## 9. Success metrics

| Metric | Baseline | Phase gate | Study target |
|--------|---------:|-----------:|-------------:|
| Validation macro F1 | 0.4744 | ≥ 0.55 | — |
| Validation accuracy | 53.9% | report | — |
| Raw test accuracy | 49.4% | no regression below baseline | ≥ 85% |
| Test macro F1 | 40.6% | report | — |
| Accepted validation accuracy | 65.5% at 0.44 | report with coverage | ≥ 85% |
| Accepted test accuracy | 60.0% at 0.44 | report with coverage | ≥ 85% |
| Train/test accuracy gap | ~50 points | reduce | not specified |

The program succeeds on the study line only if the final approved model measures
at least 85% on the frozen test split. A better-but-below-85% result is a valid
research outcome and must be reported honestly.

## 10. Risks

| ID | Risk | Mitigation |
|----|------|------------|
| R-001 | Overfitting persists despite tuning. | Prefer regularization, feature ablation, and data quality over more capacity. |
| R-002 | Near-duplicate leakage inflates scores. | Audit perceptual/group duplicates; test group-aware split as an approved experiment. |
| R-003 | Local dataset differs from Drive total. | Report the data root and counts with every run; do not generalize beyond it. |
| R-004 | Small classes make macro F1 unstable. | Report support, confidence intervals where feasible, and per-class results. |
| R-005 | Multiple agents edit shared pipeline files. | Freeze contracts after Phase 1; experiment code in owned modules/configs. |
| R-006 | Test set is accidentally reused for tuning. | Protocol and review; test access only in Phase 6, except the approved one-time Phase 1 baseline reproduction (`D-010`). |
| R-007 | Reproducibility fails on another machine. | Record versions, seeds, commit, and a manifest; validate from a clean checkout. |
| R-008 | 85% is not reached. | Treat as measured objective; document best result, limitations, and next data work. |
| R-009 | Integration breaks the app contract. | Contract tests against `api_classifier.dart` expectations. |
| R-010 | Ninth class is added without audit. | Hold out Thalassia; require a recorded decision and audit. |

## 11. Program acceptance criteria

The initiative is complete only when:

1. The baseline was reproduced and frozen.
2. Every phase met `ACCEPTANCE_CRITERIA.md`.
3. The selected configuration was chosen on validation only.
4. The frozen test split was scored once for the selected configuration.
5. The final artifact loads and serves through the existing API contract.
6. The final report states measured accuracy, macro F1, per-class results,
   threshold, coverage, data root, seed, environment, and commit.
7. No unresolved conflict is silently hidden.

## 12. Open decisions and discrepancies

Recorded in `reports/DECISIONS.md`; none are resolved by this PRD.

| ID | Topic |
|----|-------|
| D-001 | Nine study species vs eight trainable classes. |
| D-002 | Baseline source of truth: curated local run vs earlier locked run. |
| D-003 | Near-duplicate grouping and whether to introduce a group-aware split. |
| D-004 | Whether to include the Drive-full dataset or keep the local dataset for this initiative. |
| D-005 | Tracking and distribution of the v2 artifact. |
| D-006 | Label map documentation conflict (`0..8` vs `0..7`). |
| D-007 | App fallback confidence (`0.20`) vs server-frozen threshold (`0.44`). |
| D-008 | Proposed materiality threshold for promoting a candidate (+0.005 validation macro F1). |
| D-009 | Brief says "OpenCV preprocessing"; the repo actually uses PIL/skimage. |

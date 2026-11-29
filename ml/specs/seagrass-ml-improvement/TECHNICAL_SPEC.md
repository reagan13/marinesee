# Technical Specification — Seagrass SVM Improvement

**Document ID:** TECH-001  
**Status:** APPROVED — 18 Nov 2026  
**Prepared:** 18 Nov 2026  
**Source of truth:** Existing `ml/src`, `ml/artifacts`, and `docs/09-ml-pipeline.md`

## 1. Current architecture

```text
Drive or local dataset root
        │
        ▼
list_labeled_images()          eight trainable slugs, variant "all"
        │
        ▼
select_leaf_frames()           QC (size, contrast, habitat) + SHA-256 exact dedup
        │
        ▼
cap_per_class(400)             deterministic random cap, seed 42
        │
        ▼
split_labels()                 stratified 70/15/15, seed 42
        │
        ├── train ──► augment_train() ──► prepare/load ──► extract_vector ──► tune ──► fit
        ├── val   ─────────────────────► prepare/load ──► extract_vector ──► select
        └── test  ─────────────────────► prepare/load ──► extract_vector ──► score once
        │
        ▼
export_artifacts()             joblib + label_map + feature_spec + metrics
        │
        ▼
identify.py / serve_identify.py
        │
        ▼
Flutter ApiClassifier
```

Current model: RBF SVM, `C=100`, `gamma=0.01`, feature v3 (156 numbers),
`class_weight="balanced"`, `probability=True`, `StandardScaler`.
Baseline run: `ml/artifacts/runs/20261106T172238348Z-svm/`.

Implementation note: the brief describes OpenCV preprocessing, but the current
repo has no OpenCV dependency. Preprocessing uses Pillow and scikit-image
(`ml/requirements.txt`; `ml/src/preprocess.py`; `ml/src/leaf_focus.py`). Do not
add OpenCV only to match wording. See D-009.

## 2. Dataset contract

| Item | Contract |
|------|----------|
| Study species | Nine slugs in `STUDY_SPECIES` (`ml/src/dataset_contract.py:9-19`). |
| Trainable species | Eight slugs; `thalassia_hemprichii` is `HELD_OUT_SPECIES`. |
| Variant | `all` folders only; `research-grade` and `- Copy` are excluded. |
| Root | Default local `assets/species/Seagrass`; Drive root is documented in `data/README.md`. |
| Image size | 256×256 RGB after EXIF transpose and optional plant crop. |
| Split | Stratified 70/15/15, seed 42, generated at run time. |
| Per-class cap | 400 before split. |
| QC | Drop unreadable, `< 64 px` side, pixel std `< 8`, and habitat frames (top-third sky ≥ 0.50 and plant fraction `< 0.02`). Habitat is waived for a class that would fall below 15 kept photos. |
| Duplicates | Exact-byte SHA-256 dedup before split. Near-duplicates are NOT currently handled. |
| Class labels | Folder slug is the label; no manual relabeling in this initiative. |

Baseline counts on the local root: 2,175 listed → 2,058 kept → 117 skipped
(106 habitat, 11 duplicate). Per-class cap 400 leaves 1,632 images: 1,142 real
train, 245 validation, 245 test. Train-only augmentation raises the training
rows to 1,667. These are `n_train`/`n_val`/`n_test` in the baseline record.

**Dataset ambiguity:** the local root is not the Drive total. Every experiment
must state its data root and counts. A score from the local root must not be
described as a Drive/full-dataset score.

## 3. Training pipeline

Required order; changing the order is a shared-contract change:

1. List images from approved folders.
2. QC and exact dedup before the split.
3. Cap per class (seed 42) if enabled.
4. Stratified split.
5. Load/prepare train, validation, and test separately.
6. Augment train only, after the split.
7. Extract features with one version.
8. Tune on validation.
9. Fit the selected configuration on train.
10. Freeze the acceptance threshold on validation.
11. Score test once.
12. Export artifacts and run record.

No experiment may move test data earlier in this order.

## 4. Augmentation architecture

Current curated augmentation (`ml/src/augment.py`):

- Train only.
- At most three copies per real training photo.
- Stop count = median real-train count of classes above the overall median, capped at 200.
- Kinds: horizontal flip, ±15°, ±25°, scale 0.85/1.15, brightness ±12% in HSV value with hue unchanged.
- Labels remain aligned.

Invariants:

- Validation and test are never augmented.
- Augmented copies of one source must not cross splits.
- Any new augmentation must be reproducible from the seed and logged with parameters.

Candidate experiments are defined in Phase 3. They must be implemented as
configurable experiment code, not by silently editing the shared augmenter.

## 5. Feature extraction architecture

Shared entry point: `ml/src/features.py:extract_vector(rgb, version)`.

| Group | v2 | v3 |
|-------|----|----|
| Color | Frame HSV histogram 16 bins × 3 channels; plant HSV histogram 16 × 3; plant HSV mean/std | Same |
| Texture | GLCM at 128 px, 32 levels, distances 1/2/4, six properties, mean and range over four angles | Same |
| Shape | Plant-mask blob and blade-width features (10 numbers) | v2 + 8 blade/tip numbers |
| Total length | 148 | 156 |
| Blade-width index | 144 | 144 |
| Tip index | — | 148 |

The model folder's `feature_spec.json` determines the inference version.
`identify.py` must call the same `prepare_rgb` and `extract_vector` path.

Feature candidates for Phase 4 are ablations and additions within color,
texture, and shape. No raw-pixel model, CNN embedding, or learned representation
is permitted.

## 6. SVM training strategy

Current pipeline: `Pipeline([StandardScaler, SVC])` (`ml/src/train_svm.py:23-42`).

Locked defaults:

- `class_weight="balanced"`
- `probability=True` for confidence and retake
- `random_state=42`
- RBF kernel with `C=100`, `gamma=0.01` for the baseline

Validation search space (`ml/src/tune_svm.py`): RBF `C ∈ {0.1, 0.3, 1, 3, 10,
30, 100}` × `gamma ∈ {scale, 0.001, 0.003, 0.01, 0.03, 0.1}` plus linear `C ∈
{0.01, 0.03, 0.1, 0.3, 1}`. Selection is validation macro F1, then validation
accuracy, then smaller `C`.

Phase 5 may extend or narrow this space only through the experiment protocol.
The test split must not appear in the tuning function signature.

## 7. Evaluation strategy

Report per split:

- Accuracy.
- Macro F1 (selection metric).
- Per-class precision, recall, F1, support.
- Confusion matrix.
- Train/validation gap.
- Raw test result.
- Accepted-photo accuracy, threshold, and coverage.

Acceptance threshold rule (`ml/src/identify.py:84-127`): choose the lowest
validation threshold where accepted accuracy is at least 0.85 and coverage is at
least 0.30; otherwise choose the best accepted accuracy with coverage at least
0.50. The chosen threshold is frozen into metrics and reused on test.

Test is scored once per approved experiment batch. Re-scoring after changing
the model based on test results is prohibited. The Phase 1 baseline
reproduction is a one-time approved exception under `D-010`; its test score is
evidence-only and cannot influence later selection.

## 8. Experiment code layout

Proposed, subject to orchestrator approval:

```text
ml/experiments/
  seagrass_ml/
    common/          config loading, manifests, metrics, run logging
    imbalance/       Phase 2 owned
    augmentation/    Phase 3 owned
    features/        Phase 4 owned
    svm/             Phase 5 owned
    evaluation/      Phase 6 owned
    integration/     Phase 7 owned
```

Rules:

- Shared modules under `ml/src/` are read-only to experiment agents after the
  Phase 1 freeze.
- Each experiment is selected by an explicit config.
- No notebook may contain a second copy of the pipeline.
- New dependencies require approval and a `requirements.txt` update.

## 9. Artifact management

Required artifact set per accepted configuration:

```text
<artifact_dir>/
  svm_seagrass_<version>.joblib
  label_map.json
  feature_spec.json
  metrics.json
  provenance.json      # new: commit, config, seeds, data root, counts, versions
  manifest_sha256.txt  # new: hash of the frozen split manifest
```

Constraints:

- Never overwrite `ml/artifacts/v1` or the baseline record.
- Candidate outputs go to a phase-owned directory until approved.
- `ml/artifacts/v2` remains untouched until Phase 7 approval.
- The final artifact must be loadable without the training dataset.

## 10. Inference compatibility

Server: `ml/src/serve_identify.py`.

| Contract | Value |
|----------|-------|
| Health | `GET /api/v1/health` → `{success, data:{ok, model}}` |
| Identify | `POST /api/v1/identify`, `application/octet-stream`, max 8 MiB |
| Success data | `slug`, `confidence`, `low_confidence`, `top[]` |
| Error | `{success:false, error:{message}}` |
| Model choice | v2 if present, else v1, else root joblib |
| Preprocess | Same `prepare_rgb` path as training |

Flutter reads `slug`, `confidence`, and `low_confidence`
(`app/lib/classify/api_classifier.dart:75-94`). These keys and types must not
change without an approved decision and an app change.

Known mismatch: the app's local fallback is `0.20`
(`app/lib/classify/identify_config.dart:18`), while the server sends the frozen
`0.44`. The app prefers the server boolean, so behavior is correct when the
server is present. Recorded as D-007; not changed by this initiative.

## 11. Proposed improvements by phase

These are hypotheses, not guaranteed wins:

| Phase | Candidates |
|-------|------------|
| 2 Imbalance | Class-weight variants, controlled sampling, targeted train-only augmentation. |
| 3 Augmentation | None, current curated set, geometric-only, photometric-only, combined. |
| 4 Features | Color/texture/shape ablations, morphology and blade descriptors, segmentation quality, feature selection, PCA or similar reduction. |
| 5 SVM | Kernel comparison, `C`/`gamma` refinement, regularization, class-weight interaction. |
| 6 Evaluation | Validation comparison, confusion analysis, error slices, final selection. |
| 7 Integration | Artifact export, model load, API contract test, documentation update. |

## 12. Change control

The following are shared contracts. Changing any requires a decision record and
orchestrator approval:

- `ml/src/dataset_contract.py`
- `ml/src/preprocess.py` (`prepare_rgb`, `load_prepared`, QC thresholds)
- `ml/src/features.py` (`extract_vector`, feature specs)
- `ml/src/split.py`
- `ml/src/train_svm.py`
- `ml/src/tune_svm.py` default grid semantics
- `ml/src/identify.py`
- `ml/src/serve_identify.py`
- `ml/artifacts/v1/**`
- `ml/artifacts/v2/**`

Experiment agents add files under their owned experiment directory and do not
edit the shared files above.

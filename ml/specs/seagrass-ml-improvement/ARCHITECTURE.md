# Architecture — Seagrass SVM Improvement

**Document ID:** ARCH-001  
**Status:** APPROVED — 18 Nov 2026  
**Prepared:** 18 Nov 2026

## 1. Existing architecture

```text
┌──────────────────────────────────────────────────────────────────┐
│ Flutter Android app (app/)                                       │
│  camera/gallery → ApiClassifier → POST /api/v1/identify          │
│  result screen  → species profile + 3D viewer                    │
└───────────────────────────────┬──────────────────────────────────┘
                                │ HTTP, octet-stream, ≤ 8 MiB
┌───────────────────────────────▼──────────────────────────────────┐
│ Python identify API (ml/src/serve_identify.py)                   │
│  identify_bytes → prepare_rgb → extract_vector → SVM             │
│  returns slug, confidence, low_confidence, top[]                 │
└───────────────────────────────┬──────────────────────────────────┘
                                │ joblib + sidecar JSON
┌───────────────────────────────▼──────────────────────────────────┐
│ Artifacts (ml/artifacts/v1, v2, root)                            │
└───────────────────────────────┬──────────────────────────────────┘
                                │ produced by
┌───────────────────────────────▼──────────────────────────────────┐
│ Training pipeline (ml/src)                                       │
│  list → QC/dedup → cap → split → augment(train) → features       │
│  → tune on validation → fit → score test once → export           │
└───────────────────────────────┬──────────────────────────────────┘
                                │ reads
┌───────────────────────────────▼──────────────────────────────────┐
│ Dataset (Google Drive or local mounted root; not in git)         │
└──────────────────────────────────────────────────────────────────┘
```

## 2. Proposed architecture for this initiative

The production path stays unchanged. A parallel experiment layer is added.

```text
ml/specs/seagrass-ml-improvement/     this contract
ml/experiments/seagrass_ml/           new, phase-owned experiment code
ml/src/                               frozen shared pipeline after Phase 1
ml/artifacts/                         baseline preserved; candidates isolated
ml/artifacts/candidates/<phase>/<id>/ new candidate outputs
```

The experiment layer may:

- import shared functions from `ml/src`;
- build alternative configs, feature variants, sampling, and augmentation;
- write candidate artifacts and run records under its own path.

The experiment layer may not:

- edit shared contracts after freeze;
- write into `ml/artifacts/v1` or `ml/artifacts/v2`;
- change `serve_identify.py` response keys;
- create a second preprocessing or feature implementation.

## 3. Component responsibilities

| Component | Responsibility | Owner |
|-----------|----------------|-------|
| `dataset_contract.py` | Species, variant, size, seed, split ratios | Orchestrator |
| `inventory.py` / `select_frames.py` | Listing, QC, exact dedup | Orchestrator |
| `preprocess.py` | `prepare_rgb`, resize, QC, base augment primitives | Orchestrator |
| `features.py` | v2/v3 vector extraction | Orchestrator |
| `split.py` | Stratified split | Orchestrator |
| `train_svm.py` | Pipeline, evaluation, artifact export | Orchestrator |
| `tune_svm.py` | Validation search | Orchestrator |
| `identify.py` | Single-photo inference and threshold | Orchestrator |
| `serve_identify.py` | HTTP API | Orchestrator |
| `ml/experiments/.../imbalance` | Phase 2 experiments | Agent 2 |
| `ml/experiments/.../augmentation` | Phase 3 experiments | Agent 3 |
| `ml/experiments/.../features` | Phase 4 experiments | Agent 4 |
| `ml/experiments/.../svm` | Phase 5 experiments | Agent 5 |
| `ml/experiments/.../evaluation` | Phase 6 comparison | Agent 6 |
| `ml/experiments/.../integration` | Phase 7 packaging | Agent 7 |
| `reports/` | Logs, decisions, final report | Orchestrator |

## 4. Data flow

```text
raw photos (Drive/local)
   │
   ├─ listing: approved slug + variant "all"
   ├─ QC: unreadable / too small / low contrast / habitat
   ├─ exact dedup: SHA-256
   ├─ optional cap: 400/class, seed 42
   ▼
frozen split manifest (train / validation / test)
   │
   ├─ train: augment → prepare → features
   ├─ validation: prepare → features
   └─ test: prepare → features (locked)
```

The split manifest is the central contract. Once frozen, every phase must use
the same file hashes and labels. The manifest must not contain image bytes.

## 5. Training flow

```text
config
  → load split manifest
  → load/prepare images per split
  → augment train only
  → extract one feature version
  → validation search
  → select by validation macro F1
  → fit selected config
  → freeze threshold on validation
  → score test once
  → write metrics + artifact + provenance
```

## 6. Experiment flow

```text
Phase 1 freezes baseline + manifest
        │
        ├────────┬────────┬────────┐
        ▼        ▼        ▼        ▼
   Phase 2   Phase 3   Phase 4   Phase 5
   imbalance augment   features  SVM
        └────────┴────────┴────────┘
                     │
                     ▼
              Phase 6 evaluation
                     │
                     ▼
              Phase 7 integration
```

Phases 2–5 may run in parallel only after Phase 1 is APPROVED and the manifest,
feature interface, metrics schema, and run-record schema are frozen.

## 7. Integration boundaries

| Boundary | Contract |
|----------|----------|
| Dataset → pipeline | Slug folders, `all` variant, 256×256, seed 42. |
| Pipeline → features | One feature version per run; length and indices from `feature_spec.json`. |
| Features → SVM | Finite numeric matrix, no raw images. |
| SVM → artifact | joblib plus sidecars. |
| Artifact → API | `slug`, `confidence`, `low_confidence`, `top[]`. |
| API → app | Existing JSON keys; no Flutter change required. |
| Reports → study | No unverified accuracy; no claim of 85% without measurement. |

## 8. File ownership

- **Orchestrator only:** shared files in `ml/src/`, `ml/artifacts/v1/**`,
  `ml/artifacts/v2/**`, specs, decisions, final report.
- **Agent 2:** imbalance experiment files, Phase 2 reports.
- **Agent 3:** augmentation experiment files, Phase 3 reports.
- **Agent 4:** feature experiment files, Phase 4 reports.
- **Agent 5:** SVM experiment files, Phase 5 reports.
- **Agent 6:** evaluation scripts and comparison reports.
- **Agent 7:** integration scripts, candidate artifact packaging, final validation.

Ownership is enforced by branch and review. An agent that needs a shared change
must request it; it must not edit the shared file.

## 9. Deployment and runtime

- Local: repo-root `.venv`, Python 3.12, CPU.
- Colab: optional for full Drive data; notebooks import `ml/src`.
- Phone: unchanged; app calls the laptop/web API with `adb reverse` or
  `IDENTIFY_API_URL`.
- No emulator is part of this initiative.

## 10. Architecture constraints

- SVM only.
- No second preprocessing path.
- No second feature extractor.
- No on-device model export.
- No app UI changes.
- No dataset commits.
- No silent contract changes.

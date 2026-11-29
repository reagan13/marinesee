# ML Pipeline

> Handoff scope: the packaged photos cover the incoming collection. References to earlier datasets and runs describe work preserved in the original checkout.

## Active Version 4 ResNet-18

**IMPLEMENTATION** — Version 4 uses ImageNet-pretrained ResNet-18 as its sole active classifier. Fine-tune on image pixels with a nine-output classification head. Start with one training configuration on Colab GPU and the original training photos. The [study amendment](source/resnet18-methodology-amendment.md) describes the revised objective and methodology. The [Version 4 workspace](../resnet/README.md) describes the data and next experiments.

- **Dataset:** Use the existing Version 4 split manifest. It assigns 8,696 originals to training, 382 to validation, and 471 to test. Keep validation and test images full and preserve their assignments. Incoming photos without observation IDs are training-only. Visual matching cannot establish that every incoming photo is independent.
- **Preprocessing:** Decode as RGB, apply EXIF orientation, then apply the recorded resize and normalization consistently in evaluation and inference. Record any training-only augmentation and preserve the label order.
- **Evaluation:** Log training and validation cross-entropy loss and accuracy per epoch. Select the checkpoint on validation macro F1. Report accuracy, macro F1, per-species precision, recall, F1 and support, and a confusion matrix. Use the test set once after selection. The study target is at least 85% test accuracy.
- **IMPLEMENTATION:** The first [Version 4 ResNet-18 baseline](../resnet/README.md) completed with 44.16% held-out test accuracy.
- **OPEN:** Android export and physical-phone verification. Confirm prediction agreement and latency on a physical Android device before deployment.

## Historical SVM methodology and results

The sections below document prior runs and the earlier study draft.

**STUDY** — Chapter 2 (algorithm choice), Chapter 3 Model Building, specific objective 4.

The classifier is a **Support Vector Machine** on **extracted features**. It is not a CNN and not YOLO.

## Why SVM (do not reopen casually)

The paper’s Table 1 argument:

| Model | Why the study rejected or kept it |
|-------|-----------------------------------|
| SVM | Works on small/medium sets; low compute; no GPU required; selected |
| ANN | Needs more labeled data; heavier |
| CNN | Highest published accuracy only with large data + GPU; overfitting risk on this set |

MarineSee’s dataset is **localized and self-collected**. That is the reason for SVM. Colab having a GPU does **not** change the study choice. Use the GPU for resize/augment if useful; still train SVM.

## Dataset

**STUDY:**

- Collected at Lawigan, Taitaidaga, Manguihay, and Pujada Bay
- Leaf and canopy images
- Nine species folders as ground truth
- Split **70% / 15% / 15%** train / validation / test
- Imbalance expected; augment under-represented classes
- Augment: random flip, rotation, zoom
- Total image count in the paper is still `[INSERT NUMBER]`

**IMPLEMENTATION:** images live on **Google Drive**, not in git. Counts: `ml/artifacts/inventory.md`. Training uses **eight** classes (`TRAINABLE_SPECIES`) from the **`all`** folders. *Thalassia hemprichii* stays held out. Resize **256×256**. Split seed **42**.

The curated local run (`python ml/src/train_curated.py`, 6 Nov 2026) listed **2,175** photos, kept **2,058** after the habitat rule and **11** exact-duplicate drops, then capped Enhalus and *H. ovalis* at 400. Phase 6 froze that model and scored the held-out test **once**: **49.39%** raw accuracy and **0.4057** macro F1 on 245 photos; **60.00%** accepted accuracy at **59.18%** coverage with threshold **0.44**. The study line is **85%** and remains **UNMET**. The earlier locked run on the unfiltered local set was **42.1%** test accuracy. Record: `ml/artifacts/runs/20261106T172238348Z-svm/record.md`; official evidence: `ml/artifacts/candidates/phase-06/official_test/official_metrics.json`. Local *H. pinifolia* is 85 photos, so this is the laptop score, not a Drive-full score.

**OPEN:** *Thalassia* source; final image size.

## Preprocess

Order from Figure 9 / Chapter 3:

1. Select images that actually show leaf shape, blade width, color
2. Resize to one fixed size (**IMPLEMENTATION:** 256×256)
3. Check class counts; augment minority classes
4. Label via species folders

**IMPLEMENTATION:** `qc_reason` drops a habitat frame when the top third is sky-like (sky fraction ≥ 0.50) and the green mask covers under 2% of the frame. Brown and pale blades stay. A class that would fall under 15 kept photos skips that habitat rule; on this local run no class needed the waiver (*H. minor* kept 23 of 24). Exact duplicate file bytes are removed before the split. Train copies are at most three per real photo: horizontal flip, rotations of ±15° and ±25°, scale 0.85–1.15, and brightness ±12% with hue left unchanged. A class stops at the median count of the larger classes, and never past 200 added up to that cap. Validation, test, and user photos are not augmented. `prepare_rgb` still crops a mid-size plant and then resizes. Identify uses that same path.

At inference, apply the **same resize and color assumptions**. Do not augment user photos.

## Feature extraction

**STUDY** names:

| Family | Paper wording | Typical implementation (IMPLEMENTATION until locked) |
|--------|---------------|------------------------------------------------------|
| Color | Color histograms | HSV histogram of the frame and of plant-mask pixels, plus plant HSV mean / spread |
| Texture | GLCM | 128px gray, distances 1/2/4, six properties averaged over four angles plus their spread |
| Shape | Contour and blade characteristics | v2: plant-mask blobs plus skeleton blade width. v3 adds max, base, and tip width, taper, endpoint count, circularity, and axis lengths |

The SVM sees a **feature vector**, not raw pixels. **IMPLEMENTATION:** `extract_vector` defaults to v2 (148 numbers). The curated export uses v3 (156 numbers) because v2 validation macro F1 was 0.448, under the 0.55 gate. `identify.py` reads `feature_spec.json` beside the joblib and calls the same `prepare_rgb` path. The 13 Oct 2026 lock remains RBF `C=3`, `gamma=0.01` on v2, in `ml/artifacts/v1`. The curated winner, chosen on validation macro F1, is RBF `C=100`, `gamma=0.01` on v3, in `ml/artifacts/v2`. Phase 7 packages the exact frozen model in `ml/artifacts/v3/` (model SHA-256 `a38aa578…8f7c`) and keeps `v2` as the runtime default (`D-020`). The paper’s exact list stays **OPEN**.

## Train and evaluate

- Train on the 70% split.
- Tune on 15% validation. **IMPLEMENTATION:** `ml/src/tune_svm.py` fits RBF (C × gamma) and linear (C) settings with `class_weight="balanced"` on train, picks the highest validation macro F1, and never reads the test split. Notebook 02 plots train against validation macro F1 across C in place of a loss curve (an SVM has no epochs). `train_curated.py` scores the test split once, after that choice. Phase 5/6 selected `class_weight=None`; the final frozen grid is RBF `C=100`, `gamma=0.01`, v3, `A2_current`.
- Report accuracy (and preferably per-class precision/recall) on 15% test.
- Success line for the study: **≥ 85%** test accuracy. The official held-out result is **49.39%** raw accuracy and **0.4057** macro F1. Validation macro F1 is **0.4744**. Among test photos whose top-class probability is at least **0.44**, accuracy is **60.00%** and coverage is **59.18%**. That threshold was frozen on validation. Accepted validation accuracy there is **65.49%** with **57.96%** of validation photos kept. The 85% line is **UNMET** for both the raw test score and the accepted-photo claim.

Also log: confusion matrix, support per class, seed, library versions. The panel will ask.

## Export

Save, next to the model:

- label map (`0` … `7` → scientific name; eight trainable classes)
- feature-vector schema / extractor version
- metrics JSON and retake threshold
- provenance with git commit, seed, data root, counts, manifest hash, and versions

Suggested filenames under `ml/artifacts/v3/` (no images):

```text
svm_seagrass_v3.joblib
label_map.json
feature_spec.json
threshold.json
metrics.json
provenance.json
artifact_manifest.json
```

## What Colab is for

See `12-colab-and-training.md`. Short version: Colab runs this pipeline against Drive. This repo stores the code.

## Version 3 MobileNetV3-Small pilot — OPEN, NOT APPROVED

**OPEN / PENDING APPROVAL.** The classifier of record for MarineSee remains the SVM described above. A separately scoped, validation-only pilot in `version-3/` tests whether an ImageNet-pretrained MobileNetV3-Small changes validation macro F1 on the same originals-only comparison. It is not a product model, not an app change, not a train/serve contract change, and not study evidence for the 85% target. It uses the nine locked species, the saved Version 2 observation-group split, 2,035 eligible original training photos after the recorded hold, the same 382 full-photo validation set, and excludes the 471 reserved test photos.

This section records the proposed deviation before the CNN code runs. The formal paper amendment is drafted at `version-3/docs/paper-amendment-draft.md` and is **not approved**. Until an adviser/panel-approved amendment exists, the CNN result may only be reported as a pilot comparison, and the SVM remains the official model. No 85% claim may be made from this pilot; that requires a fresh, independently grouped test set scored once after the model and preprocessing are frozen. Pilot result: `version-3/results/pilot-report.md`.

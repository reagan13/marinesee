# MarineSee Version 4 AI Training Guide

> Handoff scope: the packaged photos cover the incoming collection. References to earlier datasets and runs describe work preserved in the original checkout.

MarineSee uses a photo to classify one of nine seagrass species documented for the Mati City study. Version 4 fine-tunes ResNet-18 starting from ImageNet weights. In the first Colab run on November 25, 2026, the selected checkpoint correctly classified 208 of 471 held-out photos (44.16%). The study target of at least 85% held-out accuracy remains unmet. [Version 4 run record](../resnet/README.md) · [Study methodology amendment](source/resnet18-methodology-amendment.md)

## Dataset and species

**IMPLEMENTATION** — The consolidated dataset `20261125T024743282685Z` contains 9,550 photos in `species/`. Its `split.json` assigns 9,549 photos and excludes one previously identified mislabeled photo. Preserve the saved assignments and known observation groups. The new screened photos lacked observation IDs and were assigned to training in the main split. Duplicate screening can miss photos from the same specimen or capture session. [Dataset record](../resnet/README.md)

- **Training (8,696 photos)** updates the model weights.
- **Validation (382 photos)** measures progress and determines which checkpoint to keep.
- **Held-out test (471 photos)** measures the selected checkpoint. The first baseline has already been evaluated on this split. Keep these images reserved during subsequent model development.

**STUDY** — The species below are in model output order, starting at index 0. The trainer writes this mapping to `label_map.json`. [Species names and folder slugs](11-species.md) · [Trainer](../resnet/src/train_resnet18.py)

0. *Cymodocea rotundata*
1. *Cymodocea serrulata*
2. *Enhalus acoroides*
3. *Halodule pinifolia*
4. *Halodule uninervis*
5. *Halophila minor*
6. *Halophila ovalis*
7. *Syringodium isoetifolium*
8. *Thalassia hemprichii*

## Baseline method

**IMPLEMENTATION** — Transfer learning starts with the `IMAGENET1K_V1` weights and replaces the final layer with nine outputs. The trainer fine-tunes the model for eight epochs with cross-entropy loss, AdamW, learning rate `0.0003`, weight decay `0.01`, batch size `64`, seed `42`, and CUDA mixed precision. The baseline uses the original full-frame photos without augmentation. [Training code](../resnet/src/train_resnet18.py)

Each photo is oriented using its EXIF metadata, decoded to RGB, resized to 160 × 160 with bilinear interpolation and antialiasing, and scaled to `[0, 1]`. The trainer then normalizes the RGB channels using mean `(0.485, 0.456, 0.406)` and standard deviation `(0.229, 0.224, 0.225)`. Inference must use the selected run’s preprocessing and label order. [Pipeline specification](09-ml-pipeline.md) · [Training code](../resnet/src/train_resnet18.py)

## Run the training in Google Colab

1. Use a Google account with access to the team’s Version 4 dataset. In **My Drive**, make the dataset available as `MarineSee-v4/20261125T024743282685Z.zip`. The notebook also accepts an extracted folder with the same name containing `split.json` and `species/` at its root. Keep photos, credentials, and model weights on Drive or in ignored local paths.
2. In Colab, choose **File → Upload notebook** and open [train_resnet18_colab.ipynb](../resnet/train_resnet18_colab.ipynb). Under **Runtime → Change runtime type**, select a GPU.
3. For a student practice run, add `'--originals-only'` after `str(run)` in the argument list of the final `subprocess.run` call. This comparison trains on the 2,035 existing iNaturalist training photos and uses the same 382 validation photos. The reserved test split stays untouched. The notebook as shipped runs the full baseline procedure, including its final test step.
4. Run the first code cell and authorize the Drive mount. Run the second code cell and upload [train_resnet18.py](../resnet/src/train_resnet18.py) when prompted. If Drive already contains `MarineSee-v4/train_resnet18.py`, the notebook uses that copy. Use the repository version for this procedure.
5. The notebook extracts the ZIP to Colab’s runtime storage and the trainer checks the selected image hashes against the manifest. Look under `MyDrive/MarineSee-v4/runs/` for the timestamped output folder. If the notebook reports missing files, check the ZIP name, folder layout, and mounted account. If a hash check fails, use the matching dataset archive and manifest.

## Read and report the results

- Open `run.json` for preprocessing, hyperparameters, software versions, manifest hash, and counts. Read `history.json` for per-epoch training and validation loss, accuracy, and validation macro F1.
- Use `selection.json` to identify the epoch selected by validation macro F1. `best.pt` contains those weights. Macro F1 gives every species equal weight by averaging its F1 score, which combines precision and recall.
- When a test evaluation has been run, read `test.json` for accuracy, macro F1, per-species precision, recall, F1 and support, and the confusion matrix. Support is the number of test photos for a species. Use the matrix to identify which species were confused, with actual classes in the rows and predicted classes in the columns.

The first run is recorded under `runs/20261125T080006848415Z`. Its best validation macro F1 was **0.335 at epoch 7**. On the 471-photo held-out split, test accuracy was **44.16%** and test macro F1 was **0.269**. Use that run’s saved `test.json` when adding per-species results to the capstone. [Recorded baseline](../resnet/README.md)

## Follow-up work and open items

- **IMPLEMENTATION** — The matched 160 × 160 and 320 × 320 runs used the same incoming validation photos. See the [resolution comparison report](../reports/RESNET18_RESOLUTION_COMPARISON.md) for the results and limits.
- **IMPLEMENTATION** — The originals-only and fixed balanced experiments use the same 382 validation photos for comparison. The balanced experiment may use training-source crops and fixed flip or brightness variants. Use validation results to choose among these configurations. [Version 4 experiment instructions](../resnet/README.md)
- **IMPLEMENTATION** — Incoming-source experiments use a separate photo-level split. Their metrics describe that collection. Missing capture group IDs limit independence across splits, and a new field collection is needed to measure field performance. [Incoming-source evaluation](../resnet/README.md#incoming-only-test)
- **OPEN** — Integrate the ResNet-18 methodology amendment and measured results into the capstone Word draft. [Methodology amendment](source/resnet18-methodology-amendment.md)
- **OPEN** — Export the selected model with its preprocessing settings and label map, verify agreement with the training model on shared photos, and measure inference latency on a physical Android phone. [Pipeline specification](09-ml-pipeline.md)

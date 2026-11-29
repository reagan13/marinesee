# MarineSee ResNet-18

This handoff contains the 6,661 screened incoming photos used for the nine-species incoming-only runs. The dataset lives in [data/processed/20261125T024743282685Z](data/processed/20261125T024743282685Z/). The original base split JSON remains byte-for-byte intact because the trainer verifies its hash before using an incoming manifest. The incoming split with test assigns 4,663 photos to training, 999 to validation, and 999 to test.

## Reproduce the incoming split with test

Install the packages in [requirements.txt](requirements.txt) in a CUDA-enabled Python environment. From the handoff root in PowerShell, set a fresh run directory and use the saved manifest.

```powershell
$dataset = (Resolve-Path 'resnet/data/processed/20261125T024743282685Z').Path
$split = Join-Path $dataset 'incoming-split-with-test.json'
$run = Join-Path (Get-Location).Path ('resnet/local-training/runs/reproduction-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
python resnet/src/train_resnet18.py $dataset $dataset $run --incoming-split $split --image-size 160
```

Use `--image-size 320 --skip-test` with a fresh run directory to reproduce the validation-only comparison. The two-way incoming manifest is preserved for the archived run whose final evaluation also used iNaturalist validation photos. The earlier general Colab notebook targets the consolidated study dataset from the original checkout.

## Saved results

- [160 × 160 incoming test](local-training/runs/incoming-with-test-20261125-204521/) scored 92.79% accuracy and 0.9098 macro F1 on 999 incoming test photos.
- [320 × 320 incoming validation](local-training/runs/incoming-320-20261125-205703/) scored 95.40% validation accuracy. Test accuracy is unmeasured.
- [Resolution comparison](../reports/RESNET18_RESOLUTION_COMPARISON.md) records the experiments and their limitations. Capture group IDs were unavailable for the incoming collection.

## Android export

The Android app bundles the 160-pixel incoming-test checkpoint as a float32 ONNX model. The export preserves the nine-class order and records preprocessing, checkpoint and model hashes, and CPU comparison results in the adjacent contract. Android applies EXIF orientation, antialiased bilinear resize, and RGB normalization before running ONNX Runtime on a background thread. The existing 70% UI gate uses the top softmax score. Phone validation of that gate and inference latency remains open.

The ONNX export matched all 27 sampled PyTorch top predictions, with a maximum absolute logit difference of 0.00000763. The Kotlin resize and normalization matched Pillow 13.0.0 exactly across 24 synthetic inputs covering all eight EXIF orientations. Android image decoding and timing still need a physical-device check.

To regenerate the assets, install `onnx==1.20.1`, `onnxruntime==1.23.2`, and `onnxscript==0.5.7` in the training environment and run from the handoff root.

```powershell
python resnet/src/export_android.py resnet/local-training/runs/incoming-with-test-20261125-204521 resnet/data/processed/20261125T024743282685Z app/android/app/src/main/assets/resnet
```

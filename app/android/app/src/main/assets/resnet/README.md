# Bundled model (not in git)

`resnet18.onnx` is a generated binary. Keep it on Google Drive or regenerate it locally; do not commit it.

Regenerate from the Version 4 checkpoint and split, then verify hashes in `contract.json`:

```bat
python resnet/src/export_android.py <run-dir> <split-dir> app/android/app/src/main/assets/resnet
```

`contract.json` stays in git with class order, preprocessing, and hashes.

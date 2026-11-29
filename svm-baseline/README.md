# MarineSee SVM baseline

## Incoming-only comparison

This run uses the same 4,663 training, 999 validation, and 999 test photos as the 160 × 160 ResNet-18 run. The SVM uses the existing 448-feature full-photo extractor. Scaling is fitted on training photos. The search ranks 32 configurations by validation macro F1, then by validation accuracy and grid order. Test photos are scored after model selection.

On the same 999 test photos, SVM scored **77.38% accuracy (773/999)** and **0.7265 macro F1**. ResNet-18 scored **92.79% accuracy (927/999)** and **0.9098 macro F1**, a gain of **15.42 percentage points** and **0.1833 macro F1**. [Test metrics](incoming-only/test.json) · [Selection](incoming-only/selection.json) · [Saved model](incoming-only/model.joblib)

The selected model uses an RBF kernel, C = 10, gamma = 0.001, and balanced class weights. This comparison measures performance within the incoming collection. Capture-group IDs were unavailable.

To reproduce from the handoff root, use Windows PowerShell and Python with `numpy`, `scikit-learn==1.9.1`, `joblib`, and `threadpoolctl`.

```powershell
$dataset = 'resnet/data/processed/20261125T024743282685Z'
$run = 'svm-baseline/incoming-only-reproduction'
python svm-baseline/train_incoming.py fit $dataset $run
& svm-baseline/extract_incoming_test.ps1 -Dataset $dataset -Run $run
python svm-baseline/train_incoming.py test $dataset $run
```

## Earlier SVM runs

[Consolidated originals run](consolidated-originals/svm-originals/) preserves a saved SVM candidate trained on 6,661 incoming photos plus 2,035 iNaturalist originals, with zero training crops. [Candidate 16](consolidated-originals/svm-originals/candidates/originals/16/result.json) scored 35.60% accuracy and 0.1740 macro F1 on 382 validation photos.

[Historical SVM artifacts](../ml/artifacts/) contains the earlier packaged models. This folder also keeps the earlier training code, split records, and evaluation reports. Historical runs may require datasets retained in the original Documents checkout.

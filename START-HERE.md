# MarineSee Final Handoff

[ResNet-18](resnet/README.md) is the active nine-species classifier. [SVM baseline](svm-baseline/README.md) preserves earlier models and results for reference.

- [Incoming photo dataset](resnet/data/processed/20261125T024743282685Z/) contains 6,661 screened photos and the exact split manifests.
- [ResNet checkpoints and evaluations](resnet/local-training/runs/) contains the three incoming-source runs. The 160-pixel checkpoint scored 92.79% on the 999-photo same-source test. The 320-pixel checkpoint reached 95.40% validation accuracy and has no test result.
- [Saved SVM candidate](svm-baseline/consolidated-originals/svm-originals/candidates/originals/16/) trained on 8,696 originals, including 6,661 incoming photos and 2,035 iNaturalist photos, with zero crops. Its 35.60% validation result comes from a different split. See the new same-split comparison below.
- [Capstone files](docs/source/), [reports](reports/), [Flutter app](app/), and [supplemental documents](supplemental/) provide the study and app materials.

On the same 999 test photos, SVM scored **77.38% accuracy (773/999)** and **0.7265 macro F1**. ResNet-18 scored **92.79% accuracy (927/999)** and **0.9098 macro F1**, a gain of **15.42 percentage points** and **0.1833 macro F1**. [Incoming-only SVM results](svm-baseline/incoming-only/test.json)

The earlier 44.16% held-out study result remains documented in the reports. The incoming performance is measured on a same-source photo split with no capture-group IDs. Android export and phone verification remain open. The original Documents checkout retains the earlier datasets and MobileNet pilot.
The older crop review and prepared Version 1 photos are stored outside this handoff in the sibling MarineSee-Excluded-Data folder.

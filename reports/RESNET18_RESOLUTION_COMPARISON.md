# MarineSee ResNet-18 Resolution Comparison

> Handoff scope: the packaged photos cover the incoming collection. References to earlier datasets and runs describe work preserved in the original checkout.

**IMPLEMENTATION** — The November 25, 2026 incoming-source comparison used the same split manifest at both resolutions. Each run fine-tuned ImageNet-pretrained ResNet-18 for eight epochs on 4,663 photos from the incoming collection and selected its best checkpoint by macro F1 on the same 999 validation photos. A further 999 same-source photos were reserved for test evaluation. [Method and split](../resnet/README.md#incoming-only-test)

## Incoming-source results

- **160 × 160** selected epoch 8 with **92.69% validation accuracy** (926 of 999) and **0.9110 macro F1**. That checkpoint achieved **92.79% test accuracy** (927 of 999) and **0.9098 macro F1** on the incoming-source test split.
- **320 × 320** selected epoch 4 with **95.40% validation accuracy** (953 of 999) and **0.9467 macro F1**. The run skipped the incoming test evaluation. Its test accuracy is **unmeasured**.
- The higher resolution gained **2.70 percentage points** of validation accuracy and **0.0357 macro F1**. Per-species changes varied. For example, *Syringodium isoetifolium* recall rose from 73.33% to 96.67%, while *Halodule pinifolia* recall fell from 93.62% to 86.17%. The validation confusion matrices and per-species results accompany the handoff.

## Fixed balanced comparison

On the same 9,000 training examples and 382 iNaturalist validation photos, the eight-epoch 160 × 160 run reached **48.69% validation accuracy** and **0.3463 macro F1** at epoch 6. The 320 × 320 run recorded four epochs, with its best saved checkpoint at epoch 3 reaching **51.83% validation accuracy** and **0.3537 macro F1**. The unequal epoch counts make this a preliminary comparison. Both results are validation-only.

## Study result and limitations

**STUDY** — The separate Colab baseline at 160 × 160 achieved **44.16% accuracy** (208 of 471) and **0.269 macro F1** on the Version 4 held-out study split. The 85% study target remains unmet. The incoming results describe a single collection split by photo. Capture group IDs were unavailable, so shared specimens or capture sessions may occur across partitions. A separate 160 × 160 incoming-source run scored **93.79%** on its incoming validation photos and **19.37%** on the 382 iNaturalist validation photos, illustrating how performance changed across sources in that experiment. [Version 4 baseline and experiment scope](../resnet/README.md)

**OPEN** — Export parity, inference latency and physical Android verification remain open for Version 4. A 320 × 320 input contains four times as many pixels as 160 × 160. The runs do not establish the phone latency or field performance at either resolution.

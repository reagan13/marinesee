# MarineSee ResNet 18 Methodology Amendment

**STUDY** — MarineSee uses image classification to identify one of nine documented seagrass species from a camera or gallery photo. The educational purpose, species list, interactive 3D content, and 85% held-out accuracy target stay as specified in the capstone.

## Revised objective

Develop and evaluate an ImageNet-pretrained ResNet-18 classifier fine-tuned on labeled seagrass photographs to identify the nine documented MarineSee species, with a target of at least 85% accuracy on the held-out test set.

## Algorithm selection

The study uses transfer learning with ResNet-18. Its residual blocks learn image representations that are adapted to seagrass classification during fine-tuning. Replace the pretrained classification layer with nine outputs corresponding to the ordered MarineSee species labels. The preceding SVM used fixed color, texture and shape descriptors. The project owner stopped that search after inspecting six validation results below 50% in accuracy and macro F1. Those partial results describe the attempted SVM configurations. The performance of ResNet-18 remains to be measured.

## Dataset and preprocessing

Use the Version 4 consolidated collection and its saved assignments. The split contains 8,696 training, 382 validation, and 471 test originals. Preserve existing observation groups and evaluation assignments. New photos lack observation IDs and are assigned to training only after duplicate screening. Residual near duplicates or unknown common observations remain a limitation. The first ResNet-18 run uses original photos. Decode RGB pixels and record the required image size and normalization. Apply training augmentation only if specified in the run configuration. Evaluate full validation and test photos.

## Training and evaluation

Run a single initial fine-tuning configuration on Colab GPU. Record its seed, pretrained weights, optimizer, learning rate, batch size, and epoch limit. Log cross-entropy loss and accuracy by epoch on training and validation. Select the checkpoint by validation macro F1, then evaluate the selected checkpoint once on the test set. Report accuracy, macro F1, per-species precision, recall, F1 and support, and the confusion matrix. Record whether the observed test accuracy reaches the study target.

## Mobile implementation

Export the selected model with the species label order and evaluation preprocessing settings. Verify numerical agreement between the exported model and training model on shared photos, then measure inference latency on the physical Android phone. Report deployment and study results after verification.

## Reference

He, K., Zhang, X., Ren, S., and Sun, J. (2016). Deep Residual Learning for Image Recognition. Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition. [Paper](https://openaccess.thecvf.com/content_cvpr_2016/html/He_Deep_Residual_Learning_CVPR_2016_paper.html)

**OPEN** — Integrate these changes into the capstone Word draft, including the SVM references in the objectives, scope, conceptual framework, algorithm-selection discussion, model-building methodology, and associated figures and tables. No revised performance or panel approval is recorded.

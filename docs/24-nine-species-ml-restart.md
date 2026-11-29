# Nine-species SVM restart

**IMPLEMENTATION** · 21 November 2026

Build a separate nine-output prototype from the fixed [review manifest](../data/raw/nine-species-manifest.json). The [readiness audit](../reports/NINE_SPECIES_BENCHMARK_READINESS.md) describes why the pool cannot support a nine-species benchmark. Treat every new score as exploratory and specific to cleared groups held out from this run. Earlier use of some photos in the historical development pool is documented in the manifest and earlier row-level exposure is partly unknown.

## Phase 1 · Verify the split

**Status:** Verified. Two independent allocations produced byte-identical split JSON. The metadata audit checked 245 historical official-test originals across 229 observations and excluded 228 linked capture groups. The development pool has 1,243 photos across 861 groups. [Split verification](../ml/artifacts/nine-species-prototype/split_verification.json)

Pin the manifest bytes and check group links using observation IDs, exact source photo IDs, stored image digests and audited capture links. Exclude the entire group when it touches the historical official test or its unresolved duplicate link. Check the historical 245 rows and their known identifiers from metadata only.

For each species with at least three cleared groups, deterministically reserve one for the new test and distribute the others across two grouped development folds. With two cleared groups, use both in development so the species can appear in both validation folds. With fewer than two, use any eligible records for training only. Hold out entire groups and validate and test on cleared originals. The final model refits on the development pool. Within training, use source-screened labels as weak labels when photo review is pending or inconclusive and the source screen still passes. The fixed pool's *Halophila minor* photos require this assumption.

- **Validation and test:** *Cymodocea rotundata*, *Cymodocea serrulata*, *Enhalus acoroides*, *Halophila ovalis*, *Syringodium isoetifolium*, and *Thalassia hemprichii*. Each has one cleared group per validation fold and one for test.
- **Validation only:** *Halodule uninervis*, with one cleared group per validation fold.
- **Training only:** *Halophila minor* (six weak-label photos across five groups) and *Halodule pinifolia* (31 weak-label photos across 24 groups). Photo review of the six *H. minor* frames remained inconclusive.

## Phase 2 · Build and train

**Status:** Complete. Trained both baseline folds and refitted the selected model on 1,243 development photos. All nine labels were present in both training folds and the final fit. The development stage opened zero new or historical test photos. [Trial log](../ml/artifacts/nine-species-prototype/trials.json)

Implement EXIF-aware RGB preprocessing and independent color, texture and edge features. Fit the scaler within each fold. Start with an RBF SVM at `C=1`, `gamma="scale"`, without augmentation or class weighting.

## Phase 3 · Diagnose and iterate

**Status:** Complete. Retained the unweighted baseline after two consecutive rejections. Both alternatives increased the median but improved only one of two folds. [Trial log](../ml/artifacts/nine-species-prototype/trials.json)

Record train and validation macro F1, per-species recall and multiclass hinge loss in each fold. Change one setting only for a consistent fit problem. Keep a trial only when median validation macro F1 strictly increases and a majority of paired folds improve. Stop after six trials including the baseline, two consecutive rejected trials, or insufficient group support. Also stop when the fold diagnostics give no consistent fit problem to address.

Macro F1 averages over species with reference labels in the scored partition. Predictions of any of the nine labels can count as errors. Recall is null for absent reference species. Multiclass hinge loss uses the SVC's one-vs-rest decision scores as a diagnostic.

The baseline showed a consistent recall skew toward the two largest training classes, *Enhalus acoroides* and *Halophila ovalis*. Training macro F1 was 0.515 and 0.498 in the two folds, and training hinge loss was 1.122 and 1.148. Validation hinge loss was 3.441 and 3.863. Each follow-up changed only class weighting, first to inverse frequency and then to the square root of inverse frequency computed within each training fold.

- Baseline. Validation macro F1 by fold 0.184 and 0.095, median 0.139.
- Inverse-frequency weighting. Validation macro F1 by fold 0.143 and 0.214, median 0.179. Rejected.
- Square-root inverse-frequency weighting. Validation macro F1 by fold 0.184 and 0.184, median 0.184. Rejected.

## Phase 4 · Evaluate and package

**Status:** Complete. The frozen prototype scored **1 of 6** cleared test photos correctly (16.7% accuracy, 0.083 macro F1, 3.524 hinge loss). Each photo represents one cleared capture group and one species. *Halophila ovalis* was the only correct prediction. *Halodule uninervis* had validation support only. *Halodule pinifolia* and *Halophila minor* had no cleared held-out support. [Test output](../ml/artifacts/nine-species-prototype/test_metrics.json)

The configuration and fitted model were locked before test access. A separate Python process reloaded the nine-label bundle and reproduced the 94-value feature vectors bit for bit and matched predictions and decision scores on nine development photos, one source label per species. The historical official test images were not opened. The historical model and official score file hashes matched before and after the restart. The app continues to use v2. [Bundle lock](../ml/artifacts/nine-species-prototype/lock.json) · [Test access record](../ml/artifacts/nine-species-prototype/test_access.json) · [Parity check](../ml/artifacts/nine-species-prototype/inference_parity.json)

All 11 protocol and ledger tests passed. A repeat evaluation attempt was blocked before opening a test image and the recorded metrics hash matched afterward.

A development-only replay produced byte-identical split verification, trial log, lock, model binary, and inference parity record. The original test receipt and metrics retained their SHA-256 hashes. A standalone CLI smoke check loaded only the model and lock and returned nine finite decision scores for a generated input image.

## Run the experiment

From the repo root, use Python 3.13 with the package versions in [the bundle lock](../ml/artifacts/nine-species-prototype/lock.json). Keep the pinned manifest and original photos at their manifest-relative paths. The `--root` option can point to a mounted copy with the same layout. The split command reads metadata only.

To run inference with the delivered binary, install the locked dependencies in a Python 3.13 virtual environment. Inference needs the bundle, experiment code, and the input photo.

```powershell
$bundle = 'ml/artifacts/nine-species-prototype'
$versions = (Get-Content "$bundle/lock.json" -Raw | ConvertFrom-Json).versions
$pins = $versions.PSObject.Properties | ForEach-Object { "$($_.Name)==$($_.Value)" }
python -m pip install $pins
python -m ml.experiments.nine_species predict --bundle $bundle path/to/photo.jpg
```

To rebuild the split and model, write to fresh paths.

```powershell
python -m ml.experiments.nine_species split --split data/raw/nine-species-replay-split.json
python -m ml.experiments.nine_species train --split data/raw/nine-species-replay-split.json --bundle data/raw/nine-species-replay
```

The `evaluate` subcommand accepts the same arguments as `train` and records test access before decoding originals. The delivered bundle already contains that receipt and the test results. Inference emits a label and nine decision scores. The model binary is local and ignored by Git under the repository's existing artifact rule.

## Development-only follow-up

**Status:** Complete. The baseline reproduced exactly. Both follow-up trials improved one of two folds, so the run stopped after two rejections and kept the baseline. The held-out test was not run again. [Follow-up trial log](../ml/artifacts/nine-species-followup/trials.json)

Reproduce the frozen baseline in the two development folds, then test one change at a time. First, equalize each capture group's training weight within its species and reduce the weight advantage of species with many groups. If needed, try reducing `C` to one-third to limit the influence of poorly fitted training samples. A final planned trial lowers the RBF gamma to 0.003 to smooth the decision boundary. The original majority-fold and median rules apply, and two consecutive rejections stop the run.

- **Capture weighting.** Validation macro F1 changed from 0.184 and 0.095 to 0.143 and 0.333. Median macro F1 rose from 0.139 to 0.238, and validation hinge loss fell in both folds. The first fold's macro F1 declined.
- **Lower `C`.** Validation macro F1 was 0.184 in both folds. On the same seven species, training macro F1 dropped from 0.579 and 0.557 to 0.191 and 0.188. The lower training scores account for most of the smaller train–validation gap.

The follow-up scores the same 14 cleared validation photos across the two folds. Any selected candidate is development-only and needs a fresh, independently cleared test. The evaluation command rejects that candidate for this split.

```powershell
python -m ml.experiments.nine_species.followup --split data/raw/nine-species-restart-split.json --reference ml/artifacts/nine-species-prototype --out data/raw/nine-species-followup-replay
```

## Photo review for the next split

Inspected contact sheets for 31 screened *Halodule pinifolia* photos and 68 Research Grade pending *Halodule uninervis* photos. The counts represent 24 and 44 provisional capture groups. The photos below are leads for a reviewer. This pass added zero clearances.

- **Training-data correction for the next manifest.** Photo `237007664`, group `138647533`, shows a printed species ID card. It entered development training as a weak-label *H. pinifolia* image. Exclude the card from the next model's training and scoring inputs, and keep it only as review context for its capture group. Check for other ID cards and frames without an identifiable plant. [Printed card](https://www.inaturalist.org/photos/237007664)
- **H. pinifolia.** Review the unlabelled leaf close-up `237007651` from that group for an intact apex or a matching voucher. Groups `153722579` and `362956350` show connected shoots, with insufficient tip detail in the saved frames. Ask for a focused original or a close-up from each capture. [Leaf close-up](https://www.inaturalist.org/photos/237007651) · [Shoot 265536899](https://www.inaturalist.org/photos/265536899) · [Shoot 662502954](https://www.inaturalist.org/photos/662502954)
- **H. uninervis.** Group `252490030` has two visible tips in photo `452001315`, though the fine tip shape is unresolved in the saved image. Group `257567550` shows a shoot with the tips out of focus, and a separate tip close-up from group `135521568` has material covering the apex. Request a sharper view from the original capture or a linked voucher. [Photo 452001315](https://www.inaturalist.org/photos/452001315) · [Photo 462078382](https://www.inaturalist.org/photos/462078382) · [Photo 231154343](https://www.inaturalist.org/photos/231154343)
- **H. minor.** Start specialist adjudication with photo `741988752` and then review photos `633506443` and `633506513` together as one capture. Both groups need better corroboration, such as a calibrated diagnostic view or a linked voucher. [Photo 741988752](https://www.inaturalist.org/photos/741988752) · [Photo 633506443](https://www.inaturalist.org/photos/633506443) · [Photo 633506513](https://www.inaturalist.org/photos/633506513)

The frozen manifest and reported results remain tied to the original data. Previously used training groups can support development after review. For an independent test of a future model, reserve fresh cleared capture groups.

# Nine-species benchmark readiness

**BLOCKED — 21 November 2026.** The review manifest contains 2,934 photos across all nine study classes. The source and image screens retain 1,257 candidates in 867 provisional groups. The initial review and AI-assisted follow-up cleared 20 photos in 20 independent groups. Six species now have three groups each. The remaining shortages total seven groups, with three each for *Halophila minor* and *Halodule pinifolia*, and one for *Halodule uninervis*. Three groups per species is the structural minimum of one group per partition.

[Final review manifest](../data/raw/nine-species-manifest.json) · [Evidence snapshot](../data/raw/nine-species-evidence/) · [Prior validation](NINE_SPECIES_DATASET_VALIDATION.md)

## Support after screening

Listed as review-candidate photos / provisional groups. Twenty groups have documented photo-level evidence in the manifest. Pending rows have a machine-readable reason. Historical QC decisions, including waivers, are retained as evidence.

- *Cymodocea rotundata* — 80 / 51
- *Cymodocea serrulata* — 36 / 24
- *Enhalus acoroides* — 400 / 298
- *Halodule pinifolia* — 31 / 24
- *Halodule uninervis* — 159 / 116
- *Halophila minor* — 6 / 5
- *Halophila ovalis* — 305 / 187
- *Syringodium isoetifolium* — 75 / 51
- *Thalassia hemprichii* — 165 / 111

The manifest keeps MarineSee's class slugs. It maps the source name *Oceana serrulata* to `cymodocea_serrulata` and preserves the original taxon field. The exact-photo source screen uses the authorized CC0, CC BY and CC BY-NC codes with the photo URL and attribution. The Creative Commons URLs are reference links for the recorded codes. The source exports do not encode a license version. Review derivatives are thumbnails and resized detail views kept separately from the candidate image files. [Kew taxon record](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:77183513-1) · [iNaturalist photo licensing](https://help.inaturalist.org/en/support/solutions/articles/151000169918)

## Halophila minor reviewer queue

The fresh iNaturalist query returned the same 18 observations and exact photo/license records as the saved query. Nine observations were new to the historical ledger. All 16 licensed images downloaded and decoded. The existing QC rejected photo `741640788` as habitat. Capture time, observer and scene evidence reduce the nine observations to four provisional groups. Five Guam observations share an 18-minute session, including two records with matching close and wide compositions and identical timestamps. Two September Guam observations share an identical timestamp and sandy capture context. Shenzhen and the April Guam night session are the other groups. The night frames are on visual hold. Comparison with the accessible local candidates found no confirmed local-to-new match. The local capture query also supports conservatively grouping two same-date Hong Kong uploads, both already on hold. [New photos sheet](../data/raw/nine-species-sheets/minor-new.jpg) · [Local photos sheet](../data/raw/nine-species-sheets/minor-local.jpg)

I inspected the six shortlisted frames at full local resolution against the Indo-Pacific field key and published specimen measurements. The operational key and regional study use different cross-vein ranges. A partial count alone cannot reliably resolve the closest cases. [Seagrass-Watch key](https://www.seagrasswatch.org/idseagrass/) and [regional measurements](https://scialert.net/fulltext/amp.php?doi=jfas.2013.441.451)

1. Shenzhen `403895023`, photo `741988752`. The clearest blade shows roughly ten prominent lateral traces on one side, with faint traces near the apex. No calibrated scale or clear sheath view. This is the strongest candidate for specialist adjudication against *H. ovalis*. [Source photo](https://www.inaturalist.org/photos/741988752)
2. Local `347446088`, photos `633506443` and `633506513`. Paired blades and a few clear cross-veins support the genus. The faint veins near the apex and edge prevent a reliable full count. Both frames belong to one group. [Primary source photo](https://www.inaturalist.org/photos/633506443)

The three other groups are on hold for insufficient visible detail. Photos `733224495`, `763956326`, and `362932936` show the blade outlines, with sand, epiphytes, or low contrast obscuring the structures needed for species identification. Reconsider them if the observer can provide clearer diagnostic views or a keyed voucher from the same capture.

If all five eventually clear, the closest group allocation with every partition represented is 3/1/1 (60/20/20). Two held-out groups on each side would leave only one training group. Seven cleared groups permit 5/1/1 (71/14/14), so at least two additional independent groups would be needed to reach that target even if all five clear. The best sourcing route is a seagrass lab, herbarium, or field team with separately documented specimens and capture sessions, a scale, intact mature leaf margins and venation, a voucher or expert determination, and explicit reuse terms. Local observation `218805683` has ruler and vein frames but lacks an acceptable photo license in the audit. It could contribute at most one group if the rights holder supplies permission and the reviewer clears the label. [Source observation](https://www.inaturalist.org/observations/218805683)

Kew provides CC BY herbarium catalogue imagery for comparison. Pressed voucher sheets differ from the benchmark's field-photo population and are excluded from the support counts. JIRCAS documents natural-habitat, fresh-specimen and leaf close-up views from Sukorn Island. Those views are a concrete sourcing lead for a single documented locality, pending exact-photo rights and capture linkage. [Kew voucher imagery](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:431760-1/images) ? [JIRCAS fresh and field photos](https://www.jircas.go.jp/project/aquacult_Thailand/data/halophila_minor.html)

## AI-assisted visual follow-up

Reviewed all six shortlisted *Halophila minor* frames across five groups. The Shenzhen frame `741988752` shows about ten visible lateral veins on one side of the best blade, within published ranges that overlap with *H. ovalis*. The sheath and calibrated blade size are unresolved. In `633506443` and `633506513`, the paired leaves are visible but the finest veins fade toward the margins and tips. The three remaining frames (`733224495`, `763956326`, `362932936`) show leaf outlines, with sand, surface growth, or limited contrast obscuring the veins. Keep all five groups on their existing holds. [Indo-Pacific identification key](https://www.seagrasswatch.org/idseagrass/) · [Published specimen measurements](https://scialert.net/fulltext/amp.php?doi=jfas.2013.441.451)

The 31 screened *H. pinifolia* photos still have no cleared group. In `62371478`, surface growth covers the tip. In `80610039`, the shoot is visible but the tip shape and vein termination are unresolved. Two *H. uninervis* groups cleared using the pointed outer teeth and shorter central projection at the leaf tip (`205987993` and `314228399`). [Indo-Pacific identification key](https://www.seagrasswatch.org/idseagrass/)

The follow-up added 11 clearances based on the existing source labels and visible diagnostic features. Two examples follow.

- *Enhalus acoroides*, photo `348235939`, group `197682617`. The full frame shows a pale radial flower with fringed structures among long ribbon leaves, consistent with the published description of the female flower. [Source photo](https://www.inaturalist.org/photos/348235939) · [Flora of China](https://www.efloras.org/florataxon.aspx?flora_id=2&taxon_id=242320436)
- *Syringodium isoetifolium*, photo `615417482`, group `338409957`. The complete specimen shows a long cylindrical blade on a rooted shoot beside a ruler. The sibling detail `615417480` supports the cylindrical shape. Both photos are from the same group. [Source photo](https://www.inaturalist.org/photos/615417482) · [Indo-Pacific identification key](https://www.seagrasswatch.org/idseagrass/)

The additional clearances include two *E. acoroides*, two *H. uninervis*, two *H. ovalis*, two *T. hemprichii*, and one each of *C. rotundata*, *C. serrulata*, and *S. isoetifolium*. The manifest records them as AI-assisted visual review. The separate expert-confirmation field is empty.

## External sourcing follow-up

A fresh unfiltered iNaturalist query returned 25 *H. minor* observations. The seven beyond the saved 18-observation query already appear in the local manifest. Their nine photos have no photo license in the API response, and one observation is linked to the frozen test. The ruler frames in observation `218805683` remain a lead pending reuse permission and label adjudication. [Source observation](https://www.inaturalist.org/observations/218805683) · [Saved API response](../data/raw/nine-species-evidence/minor-inaturalist-followup.json)

SeagrassSpotter v1.1 contains 24 *H. minor* sightings as of 21 November 2026. The 24 available photos were reviewed and compared by SHA-256 with the entire manifest, including stored hashes for the frozen test. There were zero exact matches. The sightings reduce to 15 recorder-and-date clusters for initial triage. This is an upper bound pending capture-session evidence. The public sighting API provides photo URLs and source identifications. The archive is licensed CC BY 4.0 and links to the photos. The linked photo records carry no explicit photo reuse license. [Occurrence archive](https://www.dassh.ac.uk/ipt/resource?r=seagrassspotter&v=1.1) · [Photo screening ledger](../data/raw/nine-species-evidence/seagrassspotter-minor-review.csv)

The closest leads are `6690`, with several visible veins but an incomplete count, and `2418`, with intact material but faint veins and unclear petiole scales. `7865` shows several blades in the Philippines but needs a diagnostic close-up from the same capture. These records remain outside the benchmark pending clearer original images or a specimen ID, confirmed reuse terms, and capture-session evidence. [SeagrassSpotter 6690](https://seagrassspotter.org/sighting/6690) · [SeagrassSpotter 2418](https://seagrassspotter.org/sighting/2418) · [SeagrassSpotter 7865](https://seagrassspotter.org/sighting/7865)

The Pujada Bay survey identifies all three species with remaining shortages and reports *H. minor* at Taitaidaga. Its repository entry supplies no downloadable observation data. Davao Oriental State University lists a Pujada Bay coastal research project and a Mati intertidal seagrass study. JIRCAS documents multiple views from Sukorn Island, with at most one supported group pending original-session information and reuse permission. [Pujada Bay survey](https://davaoresearchjournal.ph/index.php/main/article/view/46) · [DOrSU project list](https://dorsu.edu.ph/list-of-internal-projects/) · [JIRCAS database and rights notice](https://www.jircas.go.jp/project/aquacult_Thailand/about.html)

### Draft request to the DOrSU Office of the Director for Research

**Subject — Request for verified seagrass photos from Mati for the MarineSee thesis**

Hello, we are preparing the MarineSee thesis benchmark for species identification in field photographs. Your Pujada Bay survey documented the species for which we still need photos. Could you connect us with the team that can share original photos or help identify separately documented captures of *Halophila minor*, *Halodule pinifolia*, and *Halodule uninervis*? Our minimum is three independent capture sessions each for *H. minor* and *H. pinifolia* and one for *H. uninervis*. Additional independent sessions would improve evaluation coverage.

For each capture, we would appreciate the date, site, photographer credit, the species determination or voucher reference, and written permission for use in our noncommercial thesis benchmark. A sharp close-up of an intact leaf and a scale would help for *H. minor*. For the two *Halodule* species, a close-up of the intact leaf tip is especially useful. Thank you for any photos, collection references, or introductions you can provide.

The university lists `rde.research@dorsu.edu.ph` for the Director for Research. This draft is ready for review and has not been sent. [DOrSU contact directory](https://dorsu.edu.ph/wp-content/uploads/2023/08/DOrSU-CC-08082023.pdf)

## Leakage and reproducibility

- Rebuilt the eight-class ledger from the frozen manifest and local metadata. Rebuilt the ninth-species ledger byte-for-byte from the saved triage input. The existing six ledger tests passed.
- Rehashed and decoded 1,632 accessible files selected by the safe worklist, including all 16 new photos. Compared historical image digests with stored hashes. The historical official test's 245 rows across 229 observation IDs were handled by metadata and stored hashes. Git reported no changes under `ml/artifacts`.
- Grouped observation IDs, exact bytes, exact source photo IDs, and manually supported duplicate or session links. Quarantined historical cross-label exact conflicts and Thalassia's documented historical conflicts. Excluded the observation groups from the unresolved protected pair `330846955 / 19727455` and all groups linked to the frozen test. Reviewed all six cross-observation dHash-8 pairs in the safe worklist. Four were different photos, and two were confirmed repeat captures. The `11418352 / 11418353` Thalassia/Ovalis capture is on cross-label hold. The `163938137 / 163938211` Ovalis repeat is grouped and the repeated rendition is held. dHash screened for similar compositions. Major crops, substantial edits, and inaccessible protected comparisons remain outside its reliable coverage. [Pair review sheet](../data/raw/nine-species-sheets/pair-review-001.jpg)
- Three builds of the updated manifest were byte-identical, including a rebuild from the installed evidence. File SHA-256 `66465dd1a06b7f84d57607d1db8b95275d0dec97c7736253ffd40d82f8706953`. Canonical SHA-256 `c487003558c5dfca95237cb77bd73b29ca20e98ea3b40ab3f6701bde1406760b`. Verified the cleared groups against the 245 frozen test metadata rows, observation IDs, source photo IDs and stored hashes. The earlier full image-audit builds also matched.
- Earlier row-level exposure outside Phase 1 is unknown. The approved evaluation claim is performance on observations held out from this training run, with historical reuse disclosed. An independent Mati City holdout would answer a separate question.

No partitions were created. Split reproducibility, validation/test composition and development-loader isolation apply once the cleared pool is allocated and a test exists. The current manifest has no partition assignment and contains 20 label-cleared rows. Resume at label clearance, prepare a deterministic 70/15/15 grouped split from cleared real photos, and verify group and test isolation before using the existing SVM. Keep augmentation, oversampling and class weighting on the training side. No training or model tuning ran.

## Rebuild from the saved evidence

Run from the repo root in a Python 3.13 environment. The image-audit step used Pillow 12.2.0, NumPy 2.4.4 and scikit-image 0.26.0. Each command that emits JSON requires a fresh output path. Use the image audit step with the generated safe worklist. The manifest can be rebuilt without decoding photos by using the saved evidence and draft ledger.

```powershell
$evidence = "data/raw/nine-species-evidence"
python -B -m ml.experiments.seagrass_ml.grouping --data-root assets/species/Seagrass --out data/raw/base-rebuild.json
python -B -m ml.experiments.seagrass_ml.grouping.nine_species --base data/raw/base-rebuild.json --review "$evidence/marinesee-thalassia-visual-triage.csv" --out data/raw/draft-rebuild.json
python -B -m ml.experiments.seagrass_ml.grouping.benchmark_worklist data/raw/draft-rebuild.json $evidence data/raw/worklist-rebuild.json
python -B -m ml.experiments.seagrass_ml.grouping.benchmark_image_audit data/raw/worklist-rebuild.json data/raw/image-audit-rebuild.json data/raw/nine-species-sheets-rebuild
python -B -m ml.experiments.seagrass_ml.grouping.benchmark_manifest --draft data/raw/draft-rebuild.json --evidence $evidence --out data/raw/manifest-rebuild.json
```

The image audit can be compared against `image-audit.json` in the evidence directory. The final command consumes that saved copy and the reviewed dispositions through `visual-decisions.json`. Keep the ignored evidence snapshot and local photo renditions together when moving the benchmark audit between machines. Live source responses can change.

## Thesis reporting and ML status

- **Scope and limitations.** The study objective covers nine seagrass species. The evaluated SVM covers eight. The public-source audit did not yield enough independently verified Halophila minor capture groups for a defensible nine-species train, validation, and test split.
- **Results and conclusion.** Report the frozen eight-species evaluation within its original protocol. The nine-species objective remains unevaluated.
- **Recommendations.** Future work should add adequately licensed, documented Halophila minor photos from independent captures, complete photo-level label clearance, and verify a grouped split before training.

Dataset preparation reached the public-evidence limit for this iteration. No new nine-species split, augmentation, or training is due on this snapshot. Augmented copies inherit their original capture group and cannot close the support gap. For the existing eight-species thesis results and demonstration, use the frozen model and evaluation records. If a future nine-species pool clears review, finalize and verify group assignment first, use the existing preprocessing and feature pipeline, apply augmentation or other imbalance handling only to training, then fit the SVM.

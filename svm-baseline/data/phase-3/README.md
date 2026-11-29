# Version 2 Phase 3 crop criteria

The current review pilot contains 83 proposed crops from 18 training photos spanning eight species. The 15-photo restart has 75 crops, and the Halophila minor supplement has eight crops from three new training observations.

## Choosing crops

- Review each original at full size and at several zoom levels. Scan the center, edges, and foreground for distinct plant regions.
- Choose tight views that show blade edges, tips, veins, surface texture, or stems. A detailed blade segment can be useful on its own.
- For every source, scan the entire frame for distinct plant regions before choosing tighter or wider views. Save overlapping crops at different scales when each shows a useful feature. Review the numbered crop boxes on the original alongside the exported crops. There is no fixed crop count or cap per photo. Keep each view that adds useful detail, such as a distinct tip, blade surface, shoot, root junction, or a wider view that shows how those parts connect. Skip near-identical rectangles that add no visible detail. Crop only views present in the original; alternate camera angles come from separate source photos.
- Record each crop's source, species, observation group, and pixel bounds. Check each rectangle against the full-resolution original.

Use training photos from the Phase 2 split. Validation and test use full photos, with test reserved for final evaluation. Augmentation is deferred.


## Full training review

Use `version-2/data/processed/phase-3/full-review/` as the single place for the crop queue, review sheets, crop files, and `crops.json` manifests. Open the [full-review folder](../processed/phase-3/full-review/) for crop review. OpenCV sheets and crop files are in the existing species and batch folders alongside their `crops.json` manifests. OpenCV crops enter those manifests as `proposed`. Record approval in the same manifest after inspecting the numbered sheet. The separate OpenCV batch directory holds the original run records only.

The queue now covers all 2,035 eligible Phase 2 training originals: 1,936 `scanned-proposed`, 84 `scanned-original-only`, and 15 `pilot-proposed`. No source remains `pending-scan`. The manifests hold 9,805 approved crops. The user approved the remaining 9,300 proposals as a batch, including the OpenCV proposals and the imported boxes. The prior 505 approvals are included in the total. All 2,035 originals have a numbered sheet in their existing species/batch folder. The imported OpenCV review contains 790 sheets and 6,320 proposed boxes; those were preserved without rerunning the OpenCV scan.

Reconciliation of the older crop-decision CSVs found 1,064 training originals with logged decisions that still showed as pending. Verification through the existing initializer and renderer imported 2,977 distinct new crop boxes plus 76 explicit original-only decisions from those records. The import initially marked new boxes `proposed`; no older record documented approval of an exact crop, and the 505 existing approvals were unchanged. Exact duplicate boxes were dropped, distinct crops were kept, and no source had conflicting records. Thirty imported rows have a one-pixel width or height at an image edge. They are in bounds and were included in the user's batch approval.

The Version 2 Cymodocea rotundata queue accounts for all 95 training originals. The crop manifests contain 284 crops from 91 originals. The remaining 4 originals have no added crop.

The Version 2 Cymodocea serrulata queue accounts for all 53 training originals. The crop manifests contain 132 crops from 50 originals. The remaining 3 originals have no added crop.

The full-resolution second pass has covered the 13 photos that initially had no crop proposals across both Cymodocea species. It added eight crops from six originals. The second pass also covered the 11 previously cropped originals in Cymodocea rotundata batch 01 and added three useful views. The second pass then covered all 12 originals in Cymodocea rotundata batch 02 and the 11 previously cropped originals in batch 03, adding 20 views. The second pass covered all 12 originals in Cymodocea rotundata batch 04 and added nine proposed crops. The second pass covered all 12 originals in Cymodocea rotundata batch 05 and added eight proposed crops. The [batch 05 decision log](cymodocea-rotundata-batch-05-second-pass.csv) records four photos with no additional crop. The second pass covered all 12 originals in Cymodocea rotundata batch 06 and added nine proposed crops. The [batch 06 decision log](cymodocea-rotundata-batch-06-second-pass.csv) records three photos with no additional crop. The second pass then covered all 21 remaining previously cropped Cymodocea rotundata photos in batches 07 and 08 and all 50 previously cropped Cymodocea serrulata photos in batches 01 through 05. It added 56 proposed crops across those seven batches and recorded 15 decisions to add no crop. The second pass is complete for both Cymodocea species. Per-batch second-pass CSVs record the decisions.

The Phase 2 split has 2,035 eligible training originals across nine species and one training label hold. The [review queue](../processed/phase-3/full-review/queue.csv) puts up to 12 originals in each species batch, sorted by observation group and source path. Each batch has an inventory. Read the source files in place at full resolution.

The kickoff rendered the 83 pilot proposals and 17 additional proposals from the Halophila minor batch. The current [queue](../processed/phase-3/full-review/queue.csv) records whether each source has a pilot, a manual scan, or an explicit original-only decision; no source is pending. Every eligible training original has a numbered sheet in `full-review/`. The approved crop decisions are recorded in the batch manifests there.

Record new full-resolution decisions in [manual-crops.csv](manual-crops.csv) using the full repository-relative source path and integer x, y, width, height. Coordinates are zero-based from the top-left in the decoded original. For an original with no useful crop, leave the four coordinate fields blank and record why. The original remains in training. Run the batch initializer and renderer from Version 2 to update the queue and render newly reviewed photos. Each sheet pairs the numbered boxes with the saved crops. The corresponding batch crops.json stores the provenance and review status.

- The renderer starts each crop at **proposed**. Record human decisions in the batch crops.json files by changing the crop decision to **approved** when accepted.
- Once the crop review is complete and approved, verify the accepted manifest rows before running prepare-features.ps1 with -ReviewApproved. The script selects only **approved** crop rows and checks their Phase 2 training provenance. Each row keeps its image kind, source path, and observation group.
- The existing extractor resizes the longest side to 128 pixels for eligible training originals, approved crops, and full validation images. The test partition is reserved for final evaluation. Augmentation and SVM training remain deferred.

## Feature extraction verification

The final local run of `version-2/src/prepare-features.ps1 -ReviewApproved` on 2026-11-22 completed with exit code 0 and wrote `version-2/data/processed/phase-3/crop-features.jsonl`. Verification of that file found 12,222 rows: 2,035 training originals, 9,805 approved training crops, 382 full validation originals (one row per validation photo), and zero test rows. Every row has exactly 448 finite numeric features. The prior 2,922-row output was preserved as `crop-features.jsonl.bak-20261122-110507` in the same folder. No `.tmp` output remains, and no SVM training was run.

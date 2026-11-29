# Version 2 Phase 1 dataset audit

## Version 2 dataset scope

Version 2 uses only the 2,918 files in the main species folders, including the unsuffixed Cymodocea rotundata folder. Research-grade copies supply cross-checks for source metadata and duplicate conflicts. Files found only in research-grade folders are outside the training pool.

The scoped manifest accounts for all 2,918 files. It flags 11 redundant copies, sets aside 10 files with cross-label conflicts and eight with visual concerns, and leaves 2,889 pending label and source permission review. The smallest remaining pool is Halophila minor with 16 candidate photos across nine provisional groups. Duplicate photos and their representatives share a related group even when their original observation IDs differ.

The authoritative files for this scope are [main-manifest.json](main-manifest.json) and [main-summary.json](main-summary.json). Rebuild them from the local inventory and recorded visual decisions with `powershell -NoProfile -File version-2/src/scope-main-dataset.ps1`, after preserving any existing scoped outputs. The local sidecars still lack license and attribution entries, and the iNaturalist API check was unreachable from this workspace. The owner chose to proceed with the downloaded collection and its folder labels for the local run. The audit preserves the original review status. The [Phase 2 split](../phase-2/README.md) uses the 2,889 candidates.

## Initial machine audit across folder variants


The machine audit covered all 4,194 JPG, JPEG, and PNG files in the nine local MarineSee species folders and their research-grade variants. All decoded. The initial manifest records 1,208 redundant copies, 12 files held for exact cross-label conflicts, and 2,974 photos pending review. All local files matched source metadata with observation and photo IDs. The sidecars lack usable license and attribution entries, so no photos have full label and permission clearance yet.

## Candidate support before manual clearance

Counts are candidate photos followed by distinct source observations. They precede the visual same-capture decisions below and can overstate independent group counts.

- Cymodocea rotundata — 157 photos, 93 observations
- Cymodocea serrulata — 86 photos, 49 observations
- Enhalus acoroides — 665 photos, 438 observations
- Halodule pinifolia — 78 photos, 38 observations
- Halodule uninervis — 374 photos, 205 observations
- Halophila minor — 24 photos, 16 observations
- Halophila ovalis — 689 photos, 379 observations
- Syringodium isoetifolium — 159 photos, 92 observations
- Thalassia hemprichii — 742 photos, 454 observations

The metadata includes 1,493 rows with no corresponding local file in the listed folder. These are missing file references, which may overlap between folder variants. They comprise 930 Halophila ovalis general-folder entries, 515 Halophila ovalis research-grade entries, and 48 Thalassia hemprichii general-folder entries.

## Duplicate and visual review

The machine audit links identical SHA-256 hashes and matching source photo IDs. It screens surviving photos for additional cross-observation near matches using a 64-bit difference hash with a Hamming distance of at most four. This heuristic can miss resized, cropped, or otherwise altered versions. Preserve observation links from duplicate records when rebuilding the eligible pool.

Visual review of the five flagged pairs found three same-species repeat captures, one repeat capture with conflicting labels, and one pair of different photos. Keep both sides of the cross-label pair on hold. Resolve a representative and carry over the observation grouping for each other confirmed repeat capture. The visual decisions are in [near-duplicate-decisions.json](reviews/near-duplicate-decisions.json).

Halophila minor has the smallest source pool. All 24 candidates received thumbnail triage. Eight need closer review for visibility, detail, or image type. The remaining 16 show a visible plant. Species identity still needs confirmation for all 24. See [triage notes](reviews/halophila-minor-triage.json) and local preview grids in this directory.

## Clearance fields from the initial audit

Verify photo-level labels and source licenses and attribution. Resolve duplicate and label conflicts, then recalculate cleared independent groups by species. Halophila minor is the first priority when assessing whether every partition can have meaningful support. These fields record the initial audit status. The local run uses the scope decision above.

The local machine outputs are `manifest.json`, `summary.json`, `exact-links.json`, `near-duplicate-review.json`, and `missing-files.json`. The review files are separate so rebuilding the inventory preserves visual decisions. To run the Windows PowerShell audit from the repository root, save the existing inventories and reviews before rebuilding, then run:

```powershell
powershell -NoProfile -File version-2/src/audit-dataset.ps1
```

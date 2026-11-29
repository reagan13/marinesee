# Version 2 Phase 2 split

The [split manifest](split.json) records 2,889 local photos across all nine species. Species folder names provide the working labels. The 11 redundant copies and 18 held photos from Phase 1 are outside the split.

- Training has 2,036 photos from 1,194 groups.
- Validation has 382 photos from 258 groups.
- Test has 471 photos from 258 groups.

The split ranks groups deterministically within each species and targets 70% training, 15% validation, and 15% test by group. Where there are at least six groups, validation and test each get at least two. Photo totals vary with the number of photos in each group. The script verified full candidate coverage, all nine species in each partition, and zero group or identical-file overlap between partitions.

The next phase uses only the training rows for crop proposals. Validation and test use full photos.

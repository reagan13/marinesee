# Dataset (Google Drive, not git)

**IMPLEMENTATION** — For the active nine-species ResNet-18 dataset, use the saved Version 4 split and Drive layout in the [student training guide](../docs/25-resnet18-student-training-guide.md). The inventory and split planning below record the earlier dataset workflow.

**STUDY:** leaf and canopy photos of the nine Mati species, from Lawigan, Taitaidaga, Manguihay, and Pujada Bay. Split 70/15/15 after we lock the files.

**IMPLEMENTATION:** the images are already on Google Drive. This folder is only a pointer.

## Do not put images here

Git will ignore common image types. If you need a local copy for debugging, keep it outside the repo or in an ignored path.

## Expected class folders

Names must match `docs/11-species.md`:

```text
cymodocea_rotundata/
cymodocea_serrulata/
enhalus_acoroides/
halodule_pinifolia/
halodule_uninervis/
halophila_minor/
halophila_ovalis/
syringodium_isoetifolium/
thalassia_hemprichii/
```

## Drive location (locked)

| Item | Value |
|------|--------|
| Folder | [Seagrass (Shared with me)](https://drive.google.com/drive/folders/1MU31a5BG3MKn1fEYV-ljhc2zS4CoE79F) |
| Folder id | `1MU31a5BG3MKn1fEYV-ljhc2zS4CoE79F` |
| Owner (as of Aug 2026) | akeroshii |
| Colab path after shortcut | `/content/drive/MyDrive/Seagrass` |
| Inventory date | Drive 30 Aug 2026; local recount 19 Sep 2026 (`ml/artifacts/inventory.md`) |
| `all` images (8 species, Drive) | 3896 — *Thalassia hemprichii* still **0** on the Drive root |
| research-grade (no copy) | 898 |
| Ovalis `- Copy` | 378 — do not mix with `all` |
| Split | not on Drive; we will split 70/15/15 later |

Drive titles are **not** our slugs. They look like `Enhalus acoroides dataset (all)` and `… (research-grade)`. Matching lives in `ml/src/dataset_contract.py`.

## What the inventory found

- Eight of nine study species are present **on the Drive root**. ***Thalassia hemprichii* was missing there.** A local dump had it nested under other taxa; those files now sit in top-level Thalassia folders (see `ml/artifacts/inventory.md`). Still held out of v1 until audited.
- *Halophila ovalis* has no folder tagged `research-grade`; only `all` (1549) and `(research-grade) - Copy` (378).
- *Halophila spinulosa* was **not** in this mount.
- Research-grade-only is not trainable: *H. minor* has **3** images; *C. serrulata* 15; *H. pinifolia* 19.

**v1 (30 Aug 2026):** train the **eight** present classes from **`all`**. Ignore ovalis `- Copy`. Hold out *Thalassia* until a folder exists. Notebook: `ml/notebooks/02_svm_v1_eight_class.ipynb`. Full table: `ml/artifacts/inventory.md`.

Colab steps: `docs/12-colab-and-training.md` and `ml/notebooks/README.md`.

## Nine-species benchmark review snapshot

The locally audited benchmark is **BLOCKED** at photo-label clearance. The [readiness report](../reports/NINE_SPECIES_BENCHMARK_READINESS.md) links the audit manifest, rebuild commands, and ignored evidence snapshot under `data/raw/`. The 16 newly sourced photo renditions are in ignored `data/raw/nine-species-minor/`. The reference local corpus is under `assets/species/Seagrass/`. The Drive inventory above records an earlier inventory date.

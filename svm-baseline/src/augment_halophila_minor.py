"""Generate a separate photometric augmentation pilot from eligible training originals."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageEnhance, ImageOps

from phase4_inputs import sha256


WORKSPACE = Path(__file__).resolve().parent.parent
SPECIES = "Halophila minor"
TRANSFORMS = (
    ("brightness-90", ImageEnhance.Brightness, 0.90),
    ("brightness-110", ImageEnhance.Brightness, 1.10),
    ("contrast-90", ImageEnhance.Contrast, 0.90),
    ("contrast-110", ImageEnhance.Contrast, 1.10),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=WORKSPACE / "data/processed/augmentation/halophila-minor")
    output = parser.parse_args().output
    split_file = WORKSPACE / "data/phase-2/split.json"
    hold_file = WORKSPACE / "data/phase-3/training-holds.json"
    photos = json.loads(split_file.read_bytes())["photos"]
    holds = {row["path"] for row in json.loads(hold_file.read_bytes())}
    eligible = sorted(
        (row for row in photos if row["split"] == "train"
         and row["species"] == SPECIES and row["path"] not in holds),
        key=lambda row: row["path"],
    )
    groups = {row["group"] for row in eligible}
    if len(eligible) != 9 or len(groups) != 5:
        raise ValueError("Expected the frozen baseline's 9 originals and 5 observation groups")
    if groups & {row["group"] for row in photos if row["split"] != "train"}:
        raise ValueError("An augmentation group crosses into validation or test")
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        staged = Path(temporary) / output.name
        staged.mkdir()
        records = []
        for number, row in enumerate(eligible, 1):
            source = WORKSPACE.parent / row["path"]
            with Image.open(source) as image:
                original = ImageOps.exif_transpose(image).convert("RGB")
            source_hash = sha256(source)
            for name, enhancer, factor in TRANSFORMS:
                file = staged / f"{number:02d}-{name}.png"
                enhancer(original).enhance(factor).save(file)
                records.append({
                    "file": file.name, "source": row["path"], "source_sha256": source_hash,
                    "sha256": sha256(file), "species": SPECIES, "split": "train",
                    "group": row["group"], "kind": "augmentation", "transform": name, "factor": factor,
                })
        manifest = {
            "split_sha256": sha256(split_file), "hold_sha256": sha256(hold_file),
            "training_originals": len(eligible), "observation_groups": len(groups), "images": records,
        }
        (staged / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        staged.rename(output)
    print(f"Saved {len(records)} training augmentations from {len(eligible)} originals in {len(groups)} groups.")


if __name__ == "__main__":
    main()

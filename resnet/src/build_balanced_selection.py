"""Build a reproducible, validation-only V4 training selection."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import random

TARGET = 1000
SEED = 42
TRANSFORMS = [
    {"flip": True, "brightness": 1.0},
    {"flip": False, "brightness": 0.88},
    {"flip": False, "brightness": 1.12},
    {"flip": True, "brightness": 0.88},
    {"flip": True, "brightness": 1.12},
]
REPO = Path(__file__).resolve().parents[2]
CROP_ROOT = REPO / "data/processed/crop-review/restart"


def approved_crops(originals):
    crops = []
    for ledger in sorted(CROP_ROOT.glob("*/review.csv")):
        with ledger.open(encoding="utf-8-sig", newline="") as stream:
            for review in csv.DictReader(stream):
                parent = originals.get(review["Original"].replace("\\", "/"))
                if parent is None or review["ReviewerDecision"] != "approve" or not review["Crop"]:
                    continue
                path = ledger.parent / "crops" / review["Crop"]
                crops.append({
                    "path": path.relative_to(REPO).as_posix(),
                    "root": "repo", "kind": "crop", "species": parent["species"],
                    "parent": parent["path"], "group": parent["group"],
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                })
    return crops


def build(source, output):
    manifest = (source / "split.json").read_bytes()
    rows = json.loads(manifest)["photos"]
    training = [row for row in rows if row["split"] == "train"]
    validation = [row for row in rows if row["split"] == "validation"]
    assert (len(training), len(validation)) == (8696, 382)
    originals = {row["source"]: row for row in training if row["batch"] == "existing"}
    crops = approved_crops(originals)
    rng = random.Random(SEED)
    species = sorted({row["species"] for row in training})
    assert len(species) == 9
    examples = []
    for label in species:
        views = [crop for crop in crops if crop["species"] == label]
        pools = {
            kind: [dict(row, root="dataset", kind=kind) for row in training
                   if row["species"] == label and row["batch"] == batch]
            for kind, batch in (("original", "existing"), ("added", "incoming"))
        }
        for pool in pools.values():
            rng.shuffle(pool)
        photos = (pools["original"] + pools["added"])[:TARGET]
        selected = photos + views[:TARGET - len(photos)]
        augmentation_sources = photos.copy()
        rng.shuffle(augmentation_sources)
        shortfall = TARGET - len(selected)
        variants = [
            dict(row, kind="augmentation", transform=transform)
            for transform in TRANSFORMS for row in augmentation_sources
        ]
        if len(variants) < shortfall:
            raise ValueError(f"{label} needs more source photos or augmentation variants")
        examples.extend(selected + variants[:shortfall])
    rng.shuffle(examples)
    assert Counter(row["species"] for row in examples) == dict.fromkeys(species, TARGET)
    result = {
        "split_sha256": hashlib.sha256(manifest).hexdigest(),
        "seed": SEED, "examples_per_species": TARGET,
        "training": examples, "validation": validation,
    }
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
    for label in species:
        counts = Counter(row["kind"] for row in examples if row["species"] == label)
        print(f"{label}: {dict(sorted(counts.items()))}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.source, args.output)

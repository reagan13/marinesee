"""Prepare a stratified photo-level split of the screened incoming collection."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random

SEED = 42
VALIDATION_FRACTION = 0.15


def main(dataset, output, with_test):
    manifest = (dataset / "split.json").read_bytes()
    grouped = {}
    seen = set()
    for row in json.loads(manifest)["photos"]:
        if row["batch"] != "incoming" or row["split"] != "train":
            continue
        if row["sha256"] in seen or not (dataset / row["path"]).is_file():
            raise ValueError(f"Duplicate hash or missing incoming photo: {row['path']}")
        seen.add(row["sha256"])
        grouped.setdefault(row["species"], []).append(row)
    if len(grouped) != 9 or len(seen) != 6661:
        raise ValueError("Expected the nine species and 6,661 screened incoming photos")

    rng = random.Random(SEED)
    photos = []
    for species, pool in sorted(grouped.items()):
        pool.sort(key=lambda row: row["path"])
        rng.shuffle(pool)
        validation_count = round(len(pool) * VALIDATION_FRACTION)
        test_count = validation_count if with_test else 0
        photos.extend(dict(row, split=split) for split, subset in (
            ("validation", pool[:validation_count]),
            ("test", pool[validation_count:validation_count + test_count]),
            ("train", pool[validation_count + test_count:]),
        ) for row in subset)
        print(f"{species}: {len(pool) - validation_count - test_count} train, "
              f"{validation_count} validation, {test_count} test")

    counts = dict(Counter(row["split"] for row in photos))
    with output.open("x", encoding="utf-8") as stream:
        json.dump({
            "policy": "Incoming-only, stratified photo-level split. Capture groups are unavailable.",
            "seed": SEED,
            "validation_fraction": VALIDATION_FRACTION,
            "test_fraction": VALIDATION_FRACTION if with_test else 0,
            "source_split_sha256": hashlib.sha256(manifest).hexdigest(),
            "counts": counts,
            "photos": photos,
        }, stream, indent=2)
    print(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--with-test", action="store_true")
    args = parser.parse_args()
    main(args.dataset, args.output, args.with_test)

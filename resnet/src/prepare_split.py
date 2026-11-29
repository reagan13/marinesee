import argparse
from collections import Counter
import json
from pathlib import Path


VERSION = Path(__file__).resolve().parents[1]


def main(run):
    data = json.loads((run / "inventory.json").read_text(encoding="utf-8"))
    holds = json.loads((VERSION.parent / "version-2/data/phase-3/training-holds.json").read_text(
        encoding="utf-8-sig"
    ))
    held = {row["path"] for row in holds}
    photos = []
    for row in data:
        if "output" not in row or (row["batch"] == "existing" and row["path"] in held):
            continue
        photos.append({
            "path": row["output"],
            "source": row["path"],
            "species": row["species"],
            "batch": row["batch"],
            "sha256": row["sha256"],
            "group": row["group"],
            "split": row["split"] if row["batch"] == "existing" else "train",
        })
    groups = {}
    for row in photos:
        if not (run / row["path"]).is_file():
            raise ValueError(f'Missing consolidated photo: {row["path"]}')
        for key in (row["sha256"], row["group"]):
            if key and groups.setdefault(key, row["split"]) != row["split"]:
                raise ValueError(f"Group or SHA-256 crosses splits: {key}")
    counts = Counter((row["species"], row["split"]) for row in photos)
    result = {
        "policy": "Preserve Version 2 evaluation assignments. Incoming photos have incomplete "
                  "observation metadata and are assigned to training only.",
        "counts": [
            {"species": species, "split": split, "photos": count}
            for (species, split), count in sorted(counts.items())
        ],
        "photos": photos,
    }
    target = run / "split.json"
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2), encoding="utf-8")
    temporary.replace(target)
    print(dict(Counter(row["split"] for row in photos)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    main(parser.parse_args().run.resolve())

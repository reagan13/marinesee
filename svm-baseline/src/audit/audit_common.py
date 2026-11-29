import csv
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "version-2"
DATA = V2 / "data"
AUDIT = DATA / "audit"
SRC = V2 / "src"
LABELS = (
    "Cymodocea rotundata", "Cymodocea serrulata", "Enhalus acoroides",
    "Halodule pinifolia", "Halodule uninervis", "Halophila minor",
    "Halophila ovalis", "Syringodium isoetifolium", "Thalassia hemprichii",
)


def ensure_dirs():
    for path in (AUDIT, AUDIT / "labels", AUDIT / "labels" / "cache",
                 AUDIT / "images", AUDIT / "pilots", AUDIT / "gallery"):
        path.mkdir(parents=True, exist_ok=True)


def read_json(path):
    with Path(path).open("r", encoding="utf-8-sig") as stream:
        return json.load(stream)


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, ensure_ascii=False)
        stream.write("\n")
    os.replace(temporary, path)


def write_csv(path, rows, fieldnames):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def image_path(relative):
    return ROOT / relative


def load_manifest():
    return read_json(DATA / "phase-1" / "main-manifest.json")


def load_split():
    return read_json(DATA / "phase-2" / "split.json")


def load_hold():
    return {row["path"] for row in read_json(DATA / "phase-3" / "training-holds.json")}


def load_grid17():
    result = read_json(DATA / "processed" / "phase-4" / "candidates" / "originals" / "17" / "result.json")
    return result["validation_predictions"], result


def feature_rows():
    path = DATA / "processed" / "phase-3" / "crop-features.jsonl"
    with path.open("r", encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def observation_url(record):
    return record.get("observation_url") or f"https://www.inaturalist.org/observations/{record['observation_id']}"


def short_path(path):
    return Path(path).name

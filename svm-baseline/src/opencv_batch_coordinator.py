from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
V2 = REPO / "version-2"
PHASE3 = V2 / "data/phase-3"
FULL_REVIEW = V2 / "data/processed/phase-3/full-review"
OUTPUT = V2 / "data/processed/phase-3/opencv-batch"
REFERENCE_COUNT = 799
PENDING_STATUS = "pending-scan"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def rows_from_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def relative(path: Path) -> str:
    return str(path.relative_to(REPO)).replace("\\", "/")


def slug(species: str) -> str:
    return species.lower().replace(" ", "-")


def decision_source(raw: str, origin: str, conflicts: list):
    source = raw.strip().replace("\\", "/")
    root = str(REPO).replace("\\", "/").rstrip("/") + "/"
    if source.lower().startswith(root.lower()):
        normalized = source[len(root) :]
        conflicts.append(
            {
                "type": "absolute_source_path_in_decision_csv",
                "file": origin,
                "original": raw,
                "normalized": normalized,
            }
        )
        return normalized
    return source


def collect_decisions(conflicts: list):
    decisions = {}
    files = sorted(PHASE3.glob("*.csv"))

    def add(source, origin, key, coords, species):
        entry = decisions.setdefault(source, {"files": [], "coords": {}, "species": set()})
        if origin not in entry["files"]:
            entry["files"].append(origin)
        if key and coords:
            entry["coords"].setdefault(key, set()).add(tuple(coords))
        if species:
            entry["species"].add(species)

    for path in files:
        for row in rows_from_csv(path):
            raw = (row.get("source") or "").strip()
            if not raw:
                continue
            source = decision_source(raw, relative(path), conflicts)
            key = str(row.get("number") or row.get("file") or "").strip()
            coords = tuple((row.get(name) or "").strip() for name in ("x", "y", "width", "height"))
            add(source, relative(path), key, coords if any(coords) else None, None)
    pilot_decisions = PHASE3 / "pilot-decisions.json"
    for row in read_json(pilot_decisions):
        raw = row.get("path") or row.get("source")
        if not raw:
            continue
        source = decision_source(raw, relative(pilot_decisions), conflicts)
        add(source, relative(pilot_decisions), "", None, None)
    manifests = sorted(FULL_REVIEW.glob("*/*/crops.json")) + [V2 / "data/processed/phase-3/crop-pilot/manifest.json"]
    for manifest in manifests:
        if not manifest.exists():
            continue
        for row in read_json(manifest):
            raw = (row.get("source") or "").strip()
            if not raw:
                continue
            source = decision_source(raw, relative(manifest), conflicts)
            key = str(row.get("number") or row.get("file") or "").strip()
            coords = tuple(str(value) for value in row.get("bounds", []))
            add(source, relative(manifest), key, coords, row.get("species"))
    for source, entry in decisions.items():
        for key, values in entry["coords"].items():
            if len(values) > 1:
                conflicts.append(
                    {"type": "conflicting_decision_coordinates", "source": source, "crop": key, "values": sorted(values)}
                )
        if len(entry["species"]) > 1:
            conflicts.append({"type": "conflicting_decision_species", "source": source, "values": sorted(entry["species"])})
    return decisions, [relative(path) for path in files]


def main() -> None:
    split = read_json(V2 / "data/phase-2/split.json")
    train = {row["path"]: row for row in split["photos"] if row["split"] == "train"}
    all_split = {row["path"]: row for row in split["photos"]}
    holds = {row["path"] for row in read_json(PHASE3 / "training-holds.json")}
    queue_rows = rows_from_csv(FULL_REVIEW / "queue.csv")
    conflicts = []
    decisions, decision_files = collect_decisions(conflicts)

    queue = {}
    for row in queue_rows:
        source = row["source"]
        if source in queue:
            conflicts.append({"type": "duplicate_queue_source", "source": source, "ids": [queue[source]["id"], row["id"]]})
            continue
        queue[source] = row

    for source, row in queue.items():
        split_row = all_split.get(source)
        if not split_row:
            conflicts.append({"type": "queue_source_absent_from_split", "source": source, "id": row["id"]})
            continue
        if split_row["split"] != "train":
            conflicts.append({"type": "queue_source_not_train", "source": source, "split": split_row["split"], "id": row["id"]})
        for field, queue_field in (("species", "species"), ("group", "group"), ("sha256", "sha256")):
            if split_row[field] != row[queue_field]:
                conflicts.append(
                    {
                        "type": "queue_split_mismatch",
                        "source": source,
                        "field": field,
                        "queue": row[queue_field],
                        "split": split_row[field],
                    }
                )
        if source in holds:
            conflicts.append({"type": "label_hold_in_queue", "source": source, "id": row["id"]})

    for source in decisions:
        if source in holds:
            conflicts.append({"type": "decision_for_label_hold", "source": source})
        if source not in all_split:
            conflicts.append({"type": "decision_source_absent_from_split", "source": source})
        elif source not in queue:
            conflicts.append({"type": "decision_source_absent_from_queue", "source": source})

    skipped = Counter()
    eligible = defaultdict(list)
    pending_with_decision = []
    for source, row in queue.items():
        split_row = all_split.get(source)
        if row["status"] != PENDING_STATUS:
            skipped["queue_status_not_pending"] += 1
            continue
        if not split_row or split_row["split"] != "train" or source in holds:
            skipped["not_eligible_training_source"] += 1
            continue
        if source in decisions:
            skipped["pending_with_logged_decision"] += 1
            pending_with_decision.append(source)
            continue
        eligible[row["species"]].append(
            {
                "id": row["id"],
                "batch": row["batch"],
                "source": source,
                "species": row["species"],
                "observation_group": row["group"],
                "observation_id": split_row.get("observation_id", ""),
                "sha256": row["sha256"],
                "image_exists": (REPO / source).is_file(),
            }
        )

    OUTPUT.mkdir(parents=True, exist_ok=True)
    worklists = OUTPUT / "species-worklists"
    worklists.mkdir(parents=True, exist_ok=True)
    species_summary = {}
    for species in sorted(eligible):
        rows = sorted(eligible[species], key=lambda item: item["source"])
        species_summary[species] = {"slug": slug(species), "eligible": len(rows), "missing_on_disk": sum(1 for r in rows if not r["image_exists"])}
        path = worklists / f"{slug(species)}.csv"
        fields = ["id", "batch", "source", "species", "observation_group", "observation_id", "sha256", "image_exists"]
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows({key: row[key] for key in fields} for row in rows)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        species_summary[species]["worklist"] = relative(path)
        species_summary[species]["worklist_sha256"] = digest

    absolute_conflicts = [item for item in conflicts if item["type"] == "absolute_source_path_in_decision_csv"]
    summary = {
        "reference_count": REFERENCE_COUNT,
        "absolute_path_decision_rows": len(absolute_conflicts),
        "absolute_path_decision_sources": len({item["normalized"] for item in absolute_conflicts}),
        "eligible_count": sum(item["eligible"] for item in species_summary.values()),
        "per_species": species_summary,
        "queue_rows": len(queue_rows),
        "training_rows_in_split": len(train),
        "label_holds": len(holds),
        "decision_sources": len(decisions),
        "decision_files": decision_files,
        "skipped": dict(skipped),
        "pending_with_logged_decision_count": len(pending_with_decision),
        "pending_with_logged_decision_examples": pending_with_decision[:10],
        "conflicts": conflicts,
    }
    worklist = {
        "reference_count": REFERENCE_COUNT,
        "eligible_count": summary["eligible_count"],
        "per_species": species_summary,
        "decision_sources": sorted(decisions),
        "conflicts": conflicts,
    }
    write_json(OUTPUT / "eligibility-summary.json", summary)
    write_json(OUTPUT / "worklist.json", worklist)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

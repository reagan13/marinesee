import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
from hashlib import sha256
from itertools import chain, combinations, product
import json
from pathlib import Path
import re
from shutil import copy2

import imagehash
from PIL import Image, ImageOps


VERSION = Path(__file__).resolve().parents[1]
REPO = VERSION.parent
REFERENCE = VERSION / "data/reference"
BASELINE = VERSION / "data/raw/inaturalist"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".heic", ".heif", ".avif"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def species_folders():
    spec = (REPO / "docs/11-species.md").read_text(encoding="utf-8")
    folders = {slug: name for name, slug in re.findall(r"\| \*([^*]+)\* \| `([a-z_]+)` \|", spec)}
    if len(folders) != 9:
        raise SystemExit("Could not read all nine species from docs/11-species.md")
    return folders


def existing_rows(species):
    split = {row["path"]: row for row in read_json(REFERENCE / "split.json")["photos"]}
    slugs = {name: slug for slug, name in species.items()}
    for record in read_json(REFERENCE / "main-manifest.json"):
        path = record["path"]
        assignment = split.get(path, {})
        yield {
            **record,
            "file": BASELINE / slugs[record["species"]] / Path(path).name,
            "batch": "existing",
            "split": assignment.get("split"),
            "group": assignment.get("group") or record.get("related_group"),
            "status": "ready" if assignment else "existing_exclusion",
        }


def incoming_rows(root, species):
    if not root.is_dir():
        raise SystemExit(f"Incoming directory does not exist: {root}")
    metadata_file = root / "metadata.csv"
    metadata = {}
    if metadata_file.is_file():
        with metadata_file.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                path = row["path"]
                if path in metadata:
                    raise SystemExit(f"Duplicate metadata path: {path}")
                metadata[path] = row
    names = {name.casefold(): name for name in species.values()}
    names.update({slug: name for slug, name in species.items()})
    for file in sorted(root.rglob("*")):
        if not file.is_file() or file.suffix.lower() not in EXTENSIONS:
            continue
        relative = file.relative_to(root)
        path = relative.as_posix()
        label = names.get(relative.parts[0].casefold()) if len(relative.parts) > 1 else None
        row = metadata.pop(path, {})
        source = row.get("source", "").strip().casefold()
        observation = row.get("observation_id", "").strip()
        yield {
            "path": path,
            "file": file,
            "batch": "incoming",
            "species": label,
            "source": source,
            "photo_id": row.get("photo_id", "").strip(),
            "observation_id": observation,
            "license": row.get("license", "").strip(),
            "attribution": row.get("attribution", "").strip(),
            "group": f"{source}:{observation}" if source and observation else None,
            "split": None,
            "status": "ready" if label else "unknown_species_folder",
        }
    if metadata:
        raise SystemExit(f"Metadata paths without scanned images: {', '.join(sorted(metadata))}")


def fingerprint(row):
    try:
        with row["file"].open("rb") as stream:
            digest = sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        actual = digest.hexdigest()
        expected = row.get("sha256")
        row["sha256"] = actual
        if row["batch"] == "existing" and expected and expected != actual:
            row["status"] = "changed_existing_file"
        with Image.open(row["file"]) as image:
            rgb = ImageOps.exif_transpose(image).convert("RGB")
            row["dhash"] = int(str(imagehash.dhash(rgb)), 16)
            row["phash"] = int(str(imagehash.phash(rgb, hash_size=16)), 16)
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        row["status"] = "unreadable_image"
        row["error"] = str(error)
        row.pop("dhash", None)
        row.pop("phash", None)


def match_pairs(existing, incoming):
    pairs = []
    for first, second in chain(product(existing, incoming), combinations(incoming, 2)):
        if "phash" not in first or "phash" not in second:
            continue
        exact = first["sha256"] == second["sha256"]
        dhash = (first["dhash"] ^ second["dhash"]).bit_count()
        phash = (first["phash"] ^ second["phash"]).bit_count()
        same_source = first.get("source") and first["source"] == second.get("source")
        same_photo = same_source and first.get("photo_id") and first["photo_id"] == second.get("photo_id")
        same_observation = (
            same_source and first.get("observation_id") == second.get("observation_id")
            and bool(second.get("observation_id"))
        ) or (bool(second.get("group")) and first.get("group") == second["group"])
        if not (exact or same_photo or same_observation or dhash <= 4 or phash <= 8):
            continue
        conflict = bool(first["species"] and second["species"] and first["species"] != second["species"])
        held_out = first.get("split") in {"validation", "test"}
        if conflict and (exact or same_photo):
            hold(first, "cross_label_match")
            hold(second, "cross_label_match")
        elif held_out:
            hold(second, "held_out_match")
        elif not exact or (first["batch"] == "existing" and first.get("split") is None):
            hold(second, "review_match")
            if first["batch"] == "incoming":
                hold(first, "review_match")
        pairs.append({
            "first_batch": first["batch"],
            "first_path": first["path"],
            "first_species": first["species"],
            "first_split": first.get("split"),
            "second_path": second["path"],
            "second_species": second["species"],
            "exact": exact,
            "same_source_photo": bool(same_photo),
            "same_observation": bool(same_observation),
            "cross_label": conflict,
            "dhash_distance": dhash,
            "phash_distance": phash,
        })
    return pairs


def hold(row, reason):
    if row["status"] == "ready":
        row["status"] = reason
    reasons = row.setdefault("hold_reasons", [])
    if reason not in reasons:
        reasons.append(reason)


def collapse_exact(rows):
    groups = defaultdict(list)
    for row in rows:
        if "phash" in row:
            groups[row["sha256"]].append(row)
    for group in groups.values():
        incoming_holds = [
            reason
            for row in group if row["batch"] == "incoming"
            for reason in row.get("hold_reasons", [])
        ]
        for row in group:
            if row["batch"] == "incoming":
                for reason in incoming_holds:
                    hold(row, reason)
        representative = next((row for row in group if row["status"] == "ready"), None)
        for row in group:
            if row["status"] == "ready" and row is not representative:
                row["status"] = "exact_duplicate"
                row["duplicate_of"] = {"batch": representative["batch"], "path": representative["path"]}


def consolidate(root, audit_only):
    species = species_folders()
    incoming = list(incoming_rows(root, species))
    if not incoming:
        raise SystemExit(f"No supported image files found under {root}")
    existing = list(existing_rows(species))
    rows = existing + incoming
    for row in rows:
        fingerprint(row)
    # An incomplete existing index cannot clear a new batch against the frozen split.
    incomplete = any(row["status"] in {"unreadable_image", "changed_existing_file"} for row in existing)
    pairs = match_pairs(existing, incoming)
    if incomplete:
        for row in incoming:
            hold(row, "incomplete_existing_index")
    collapse_exact(rows)
    output = VERSION / "data/processed" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output.mkdir(parents=True)
    folders = {name: slug for slug, name in species.items()}
    if not audit_only and not incomplete:
        for slug in species:
            (output / "species" / slug).mkdir(parents=True)
        for row in rows:
            if row["status"] == "ready":
                filename = row["sha256"] + row["file"].suffix.lower()
                destination = Path("species") / folders[row["species"]] / filename
                copy2(row["file"], output / destination)
                row["output"] = destination.as_posix()
    for row in rows:
        row["file"] = str(row["file"])
        for key, digits in (("dhash", 16), ("phash", 64)):
            if key in row:
                row[key] = f"{row[key]:0{digits}x}"
    (output / "inventory.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    fields = [
        "first_batch", "first_path", "first_species", "first_split", "second_path", "second_species",
        "exact", "same_source_photo", "same_observation", "cross_label", "dhash_distance", "phash_distance",
    ]
    with (output / "matches.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(pairs)
    summary = {
        "incoming_root": str(root),
        "incomplete_existing_index": incomplete,
        "audit_only": audit_only,
        "existing": Counter(row["status"] for row in existing),
        "incoming": Counter(row["status"] for row in incoming),
        "copied": Counter(row["species"] for row in rows if "output" in row),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(output)
    return int(incomplete)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audit and consolidate MarineSee original photos.")
    parser.add_argument("--incoming", type=Path, default=VERSION / "data/raw/incoming")
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    raise SystemExit(consolidate(args.incoming.resolve(), args.audit_only))

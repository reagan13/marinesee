import argparse
import re
from collections import Counter

from audit_common import (AUDIT, LABELS, ensure_dirs, load_grid17, load_manifest,
                          load_split, observation_url, write_csv, write_json)
from source_lookup import lookup_all, retry_errors

RANK_ORDER = {
    "species": 10, "subspecies": 20, "variety": 25, "form": 30, "genus": 40,
    "tribe": 50, "family": 60, "order": 70, "class": 80, "phylum": 90, "kingdom": 100,
}
PHOTO_ID_PATTERN = re.compile(r"/photos/(\d+)/")
SOURCE_NAME_NORMALIZATION = {
    "Oceana serrulata": "Cymodocea serrulata",
}
TAXONOMY_REFERENCE = "https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:77183513-1"


def normalize_source_name(name):
    return SOURCE_NAME_NORMALIZATION.get(name, name)


def photo_url_id(record):
    match = PHOTO_ID_PATTERN.search(record.get("photo_url") or "")
    return match.group(1) if match else None


def identification_summary(observation):
    current = [item for item in observation.get("identifications", []) if item.get("current")]
    if not current:
        current = observation.get("identifications", [])
    names = []
    for item in current:
        taxon = item.get("taxon") or {}
        name = taxon.get("name")
        rank = taxon.get("rank")
        if name:
            names.append(f"{name} ({rank})" if rank else name)
    return "; ".join(dict.fromkeys(names))


def source_identification(payload):
    observation = payload.get("observation") or {}
    taxon = observation.get("taxon") or {}
    name = taxon.get("name")
    if not name:
        return ""
    rank = taxon.get("rank")
    return f"{name} ({rank})" if rank else name


def classify(photo, payload, model_prediction, split_name):
    flags = []
    observation = payload.get("observation") or {}
    taxon = observation.get("taxon") or {}
    source_name = normalize_source_name(taxon.get("name") or "")
    photos = {item["id"] for item in observation.get("photos", [])}
    photo_id = str(photo.get("photo_id") or "")
    url_id = photo_url_id(photo) or ""
    exact_match = bool(photo_id and photo_id in photos)
    url_match = bool(url_id and url_id == photo_id)
    if payload.get("status") in ("missing", "error"):
        flags.append("missing_source_record")
    elif not observation:
        flags.append("missing_source_record")
    if payload.get("status") == "ok":
        if not photos:
            flags.append("source_photos_unavailable")
        if not exact_match:
            flags.append("exact_photo_match_uncertain")
        if not url_match:
            flags.append("photo_url_id_mismatch")
        rank = taxon.get("rank")
        if rank == "genus":
            flags.append("genus_only_source_id")
        elif rank and RANK_ORDER.get(rank, 100) > RANK_ORDER["genus"]:
            flags.append("higher_taxon_only_source_id")
        elif rank and RANK_ORDER.get(rank, 100) > RANK_ORDER["species"]:
            flags.append("below_species_source_id")
        if rank == "species" and source_name not in LABELS:
            flags.append("source_species_outside_locked_list")
        if taxon.get("is_active") is False:
            flags.append("inactive_source_taxon")
        if rank == "species" and source_name != photo["species"]:
            flags.append("source_label_disagreement")
        current_taxa = {normalize_source_name(item.get("taxon", {}).get("name"))
                        for item in observation.get("identifications", []) if item.get("current")}
        current_taxa.discard(None)
        if source_name and current_taxa and source_name not in current_taxa:
            flags.append("source_identification_conflict")
    return {
        "path": photo["path"],
        "working_label": photo["species"],
        "split": split_name,
        "observation_id": str(photo.get("observation_id") or ""),
        "photo_id": photo_id,
        "source_status": payload.get("status", "not_looked_up"),
        "source_id": str((observation.get("id") or photo.get("observation_id") or "")),
        "source_taxon_name": taxon.get("name") or "",
        "normalized_source_taxon_name": source_name,
        "source_name_normalized": source_name != (taxon.get("name") or ""),
        "source_rank": taxon.get("rank") or "",
        "source_identification": source_identification(payload),
        "current_identifications": identification_summary(observation),
        "source_quality_grade": observation.get("quality_grade") or "",
        "exact_photo_match": exact_match,
        "photo_url_id_match": url_match,
        "source_label_disagreement": "source_label_disagreement" in flags,
        "model_prediction": model_prediction or "",
        "model_prediction_disagreement": bool(model_prediction and model_prediction != photo["species"]),
        "flags": ";".join(flags),
        "evidence": f"observation={observation_url(photo)}; photo_id={photo_id}; "
                    f"fetched_at={payload.get('fetched_at', '')}",
    }


def staged_correction(row, cache):
    if not row["source_label_disagreement"]:
        return None
    blocking = {"exact_photo_match_uncertain", "photo_url_id_mismatch", "missing_source_record",
                "genus_only_source_id", "higher_taxon_only_source_id", "below_species_source_id",
                "source_species_outside_locked_list", "inactive_source_taxon",
                "source_identification_conflict"}
    if blocking.intersection(row["flags"].split(";")):
        return None
    proposed_label = normalize_source_name(row["source_taxon_name"])
    if proposed_label not in LABELS:
        return None
    payload = cache[str(row["observation_id"])]
    return {
        "path": row["path"],
        "working_label": row["working_label"],
        "source_taxon_name": row["source_taxon_name"],
        "normalized_source_taxon_name": proposed_label,
        "proposed_label": proposed_label,
        "observation_id": row["observation_id"],
        "photo_id": row["photo_id"],
        "source_identification": row["source_identification"],
        "split": row["split"],
        "evidence": row["evidence"],
        "status": "staged_not_applied",
    }


def run(refresh=False, workers=6, repair=False):
    ensure_dirs()
    if repair:
        retry_errors()
    manifest = load_manifest()
    split = load_split()
    split_paths = {row["path"]: row["split"] for row in split["photos"]}
    predictions, _ = load_grid17()
    validation_paths = sorted(path for path, name in split_paths.items() if name == "validation")
    if len(validation_paths) != len(predictions):
        raise ValueError("Grid 17 predictions do not match the validation split")
    predicted = dict(zip(validation_paths, predictions))
    observation_ids = sorted({str(row["observation_id"]) for row in manifest if row.get("observation_id")})
    cache, lookup_summary = lookup_all(observation_ids, refresh=refresh, workers=workers)
    rows = []
    for photo in manifest:
        payload = cache.get(str(photo.get("observation_id")), {"status": "not_looked_up"})
        rows.append(classify(photo, payload, predicted.get(photo["path"]),
                             split_paths.get(photo["path"], "outside_split")))
    corrections = [item for item in (staged_correction(row, cache) for row in rows) if item]
    flagged = [row for row in rows if row["flags"]]
    normalizations = [
        {
            "path": row["path"],
            "working_label": row["working_label"],
            "split": row["split"],
            "observation_id": row["observation_id"],
            "photo_id": row["photo_id"],
            "raw_source_taxon_name": row["source_taxon_name"],
            "normalized_source_taxon_name": row["normalized_source_taxon_name"],
            "source_rank": row["source_rank"],
            "source_identification": row["source_identification"],
            "taxonomy_reference": TAXONOMY_REFERENCE,
            "comparison_only": True,
            "label_changed": False,
            "evidence": row["evidence"],
        }
        for row in rows if row["source_name_normalized"]
    ]
    counts = Counter(flag for row in rows for flag in row["flags"].split(";") if flag)
    source_conflicts = [row for row in rows if row["source_label_disagreement"]]
    validation_model_disagreements = sum(row["model_prediction_disagreement"] for row in rows
                                         if row["split"] == "validation")
    summary = {
        "lookup": lookup_summary,
        "manifest_photos_checked": len(manifest),
        "split_photos_covered": sum(row["path"] in split_paths for row in manifest),
        "photos_with_any_source_flag": len(flagged),
        "flag_counts": dict(counts),
        "source_label_conflicts": len(source_conflicts),
        "source_conflicts_by_pair": dict(Counter(
            f"{row['working_label']} -> {row['normalized_source_taxon_name']}"
            for row in source_conflicts)),
        "source_name_normalizations": dict(Counter(
            f"{row['source_taxon_name']} -> {row['normalized_source_taxon_name']}"
            for row in rows if row["source_name_normalized"])),
        "source_name_normalization_reference": TAXONOMY_REFERENCE,
        "synonym_only_disagreements_cleared": sum(
            row["source_name_normalized"]
            and row["normalized_source_taxon_name"] == row["working_label"]
            for row in rows),
        "staged_corrections": len(corrections),
        "validation_model_disagreements_kept_separate": validation_model_disagreements,
    }
    fields = list(rows[0].keys())
    write_csv(AUDIT / "labels" / "source-label-flags.csv", flagged, fields)
    write_json(AUDIT / "labels" / "source-label-flags.json", {"summary": summary, "flags": flagged})
    write_csv(AUDIT / "labels" / "source-name-normalizations.csv", normalizations,
              list(normalizations[0].keys()) if normalizations else ["path"])
    write_json(AUDIT / "labels" / "source-name-normalizations.json", normalizations)
    write_csv(AUDIT / "labels" / "proposed-label-corrections.csv", corrections,
              list(corrections[0].keys()) if corrections else ["path"])
    write_json(AUDIT / "labels" / "proposed-label-corrections.json", corrections)
    write_json(AUDIT / "labels" / "label-audit.json", summary)
    print(summary)
    return summary, rows, corrections


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--repair", action="store_true")
    args = parser.parse_args()
    run(args.refresh, args.workers, args.repair)

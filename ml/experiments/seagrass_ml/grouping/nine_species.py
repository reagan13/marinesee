"""Add screened Thalassia photos to a draft ledger and report group support."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

LABEL = "thalassia_hemprichii"
LICENSES = {"cc0", "cc-by", "cc-by-nc"}
QUARANTINED = {"273757807", "335368742"}


def canonical_hash(document):
    payload = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def ninth_observations(review_path, root, base):
    observations = {}
    seen_photo_ids = set()
    seen_hashes = {
        photo["recorded_image_sha256"]
        for obs in base["observations"] for photo in obs["photos"]
    }
    old_ids = {obs["observation_id"] for obs in base["observations"]}
    with review_path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["qc_result"] != "passed" or row["review_notes"]:
                continue
            observation = row["observation_id"]
            photo_id = row["photo_id"]
            relative = Path(row["local_path"])
            expected_folder = Path("assets/species/Seagrass/Thalassia hemprichii dataset (all)")
            if relative.parent != expected_folder / "inaturalist" or not relative.name.startswith(observation + "_"):
                raise ValueError(f"Unexpected candidate path: {relative}")
            if (observation in old_ids or observation in QUARANTINED
                    or photo_id in seen_photo_ids or row["photo_license"] not in LICENSES):
                raise ValueError(f"Observation overlap, duplicate, or ineligible license: {relative}")
            digest = hashlib.sha256((root / relative).read_bytes()).hexdigest()
            if digest in seen_hashes:
                raise ValueError(f"Exact photo collision: {relative}")
            seen_photo_ids.add(photo_id)
            seen_hashes.add(digest)
            group = observations.setdefault(observation, {
                "observation_id": observation, "label": LABEL, "historical_splits": [],
                "draft_selected": True, "photos": [],
            })
            group["photos"].append({
                "photo_id": photo_id, "rel_path": relative.as_posix(),
                "image_sha256": digest, "license": row["photo_license"],
                "attribution": row["attribution"], "source_photo": row["source_photo"],
                "source_observation": row["source_observation"],
                "identification": "inaturalist_research_grade_community_label",
                "review_status": "candidate", "draft_eligible": True,
            })
    for group in observations.values():
        group["photos"].sort(key=lambda photo: photo["photo_id"])
        group["eligible_images"] = len(group["photos"])
    return [observations[key] for key in sorted(observations)]


def support(base, selected):
    parent = {obs["observation_id"]: obs["observation_id"] for obs in base["observations"] + selected}

    def component(key):
        while key != parent[key]:
            key = parent[key]
        return key

    for cluster in base["exact_duplicate_clusters"]:
        ids = cluster["observation_ids"]
        for other in ids[1:]:
            parent[component(other)] = component(ids[0])
    groups = [obs for obs in base["observations"] if obs["draft_selected"]] + selected
    exposed = {
        component(obs["observation_id"])
        for obs in base["observations"] if obs["historical_splits"]
    }
    result = {}
    for label in sorted({obs["label"] for obs in groups}):
        members = [obs for obs in groups if obs["label"] == label]
        units = {component(obs["observation_id"]) for obs in members}
        result[label] = {
            "images": sum(obs["eligible_images"] for obs in members),
            "observations": len(members),
            "components_with_exact_links": len(units),
            "components_without_recorded_phase_one_exposure": len(units - exposed),
        }
    return result, len({component(obs["observation_id"]) for obs in groups})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    base = json.loads(args.base.read_bytes())
    declared = base.pop("ledger_sha256")
    if declared != canonical_hash(base):
        raise ValueError("Base ledger hash mismatch")
    selected = ninth_observations(args.review, Path.cwd(), base)
    photos = sum(group["eligible_images"] for group in selected)
    if (photos, len(selected)) != (167, 112):
        raise ValueError(f"Expected the reviewed draft snapshot (167 photos, 112 observations), got {photos}, {len(selected)}")
    by_class, component_count = support(base, selected)
    result = {
        "schema_version": "1.0",
        "status": "nine_species_draft",
        "base_ledger_sha256": declared,
        "review_csv_sha256": hashlib.sha256(args.review.read_bytes()).hexdigest(),
        "summary": by_class,
        "total_components_with_exact_links": component_count,
        "observations": sorted(base["observations"] + selected, key=lambda obs: obs["observation_id"]),
        "historical_exact_duplicate_clusters": base["exact_duplicate_clusters"],
        "historical_dhash_candidates": base["historical_dhash_candidates"],
        "scope": {
            "exact_links": "All historical byte-identical relationships used for conservative component counts.",
            "historical_exposure": "Phase 1 records only. Earlier exposure and near-duplicate coverage remain incomplete.",
            "ninth_species": "Community labels for noncommercial thesis draft. Final test labels require review.",
        },
    }
    result["ledger_sha256"] = canonical_hash(result)
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()


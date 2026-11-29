"""Build the isolated readiness candidate feature set and verify its provenance."""

import collections
import hashlib
import json
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent.parent
ROOT = WORKSPACE.parent
SOURCE_FEATURES = WORKSPACE / "data/processed/phase-3/crop-features.jsonl"
PROPOSAL = WORKSPACE / "data/readiness/proposed-dataset-manifest.json"
SPLIT = WORKSPACE / "data/phase-2/split.json"
HOLDS = WORKSPACE / "data/phase-3/training-holds.json"
PHASE4_RUN = WORKSPACE / "data/processed/phase-4/run.json"
AUGMENTATIONS = WORKSPACE / "data/processed/augmentation/halophila-minor"
OUT = WORKSPACE / "data/processed/candidate-svm-pilot"
FEATURE_COUNT = 448
EXPECTED_COUNTS = {"training_originals": 2029, "training_crops": 9765, "validation_originals": 382}
HELD_TRAIN_PHOTOS = 6
HELD_CROPS = 40
CORRECTED_PATH = "assets/species/Seagrass/Enhalus acoroides dataset (all)/inaturalist/362276411_1_inat.jpg"


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def fingerprint(keys):
    return hashlib.sha256(json.dumps(list(keys), sort_keys=True).encode("utf-8")).hexdigest()


def crop_feature_path(record):
    marker = "full-review/"
    manifest = record["manifest"]
    if marker not in manifest:
        raise ValueError(f"Unrecognized crop manifest path: {manifest}")
    directory = Path(manifest.split(marker, 1)[1]).parent
    return (directory / record["file"]).as_posix()


def verify_augmentations(split_photos, hold_paths):
    manifest = read_json(AUGMENTATIONS / "manifest.json")
    if manifest["split_sha256"] != sha256(SPLIT) or manifest["hold_sha256"] != sha256(HOLDS):
        raise ValueError("Augmentation manifest does not match the frozen split and hold")
    if (manifest["training_originals"], manifest["observation_groups"]) != (9, 5):
        raise ValueError("Unexpected augmentation source counts")
    images = manifest["images"]
    if len(images) != 36:
        raise ValueError(f"Expected 36 augmentations, found {len(images)}")
    source_photos = {row["path"]: row for row in split_photos}
    eligible = {path for path, row in source_photos.items()
                if row["split"] == "train" and row["species"] == "Halophila minor"
                and path not in hold_paths}
    if len(eligible) != 9:
        raise ValueError("Expected nine eligible Halophila minor training originals")
    transforms = collections.Counter()
    groups = set()
    files = set()
    image_hashes = set()
    for row in images:
        if (row["species"], row["split"], row["kind"]) != ("Halophila minor", "train", "augmentation"):
            raise ValueError(f"Invalid augmentation metadata: {row['file']}")
        if row["source"] not in eligible:
            raise ValueError(f"Augmentation source is not eligible: {row['source']}")
        source = source_photos[row["source"]]
        if row["group"] != source["group"] or source["split"] != "train":
            raise ValueError(f"Augmentation group or split mismatch: {row['file']}")
        if row["factor"] not in (0.9, 1.1) or row["transform"] not in {
            "brightness-90", "brightness-110", "contrast-90", "contrast-110"
        }:
            raise ValueError(f"Unexpected augmentation transform: {row['file']}")
        if sha256(ROOT / row["source"]) != row["source_sha256"]:
            raise ValueError(f"Source hash mismatch for {row['file']}")
        if sha256(AUGMENTATIONS / row["file"]) != row["sha256"]:
            raise ValueError(f"Augmentation hash mismatch for {row['file']}")
        transforms[row["transform"]] += 1
        groups.add(row["group"])
        files.add(row["file"])
        image_hashes.add(row["sha256"])
    if groups != {source_photos[path]["group"] for path in eligible} or len(groups) != 5:
        raise ValueError("Augmentation groups do not match the five eligible observation groups")
    if transforms != collections.Counter({name: 9 for name in {
        "brightness-90", "brightness-110", "contrast-90", "contrast-110"
    }}) or len(files) != 36 or len(image_hashes) != 36:
        raise ValueError("Augmentation transforms or files are not unique and balanced")
    if groups & {row["group"] for row in split_photos if row["split"] != "train"}:
        raise ValueError("An augmentation group crosses into validation or test")
    return {
        "manifest": str(AUGMENTATIONS.relative_to(ROOT).as_posix() + "/manifest.json"),
        "manifest_sha256": sha256(AUGMENTATIONS / "manifest.json"),
        "images": 36,
        "sources": 9,
        "groups": 5,
        "transforms": dict(sorted(transforms.items())),
        "paths": sorted(eligible),
    }


def main():
    split = read_json(SPLIT)
    split_photos = split["photos"]
    hold_records = read_json(HOLDS)
    hold_paths = {row["path"] for row in hold_records}
    if len(hold_records) != 1 or hold_paths != {
        "assets/species/Seagrass/Enhalus acoroides dataset (all)/inaturalist/297273950_1_inat.jpg"
    }:
        raise ValueError("The existing training hold changed")
    augmentations = verify_augmentations(split_photos, hold_paths)
    proposal = read_json(PROPOSAL)
    photo_plan = {row["path"]: row for row in proposal["proposed_photos"]}
    crop_plan = {crop_feature_path(row): row for row in proposal["proposed_crops"]}
    if len(photo_plan) != len(proposal["proposed_photos"]) or len(crop_plan) != len(proposal["proposed_crops"]):
        raise ValueError("Proposal paths are not unique")
    held_photos = [row for row in photo_plan.values() if row["status"] == "held"]
    held_crops = [row for row in crop_plan.values() if row["status"] == "held"]
    corrected_photo = [row for row in photo_plan.values() if row["decision"] == "verified_correction"]
    corrected_crops = [row for row in crop_plan.values() if row["decision"] == "verified_correction"]
    if (len(held_photos), len(held_crops), len(corrected_photo), len(corrected_crops)) != (
        HELD_TRAIN_PHOTOS, HELD_CROPS, 1, 8
    ):
        raise ValueError("Proposal hold or correction counts changed")
    if corrected_photo[0]["path"] != CORRECTED_PATH or corrected_photo[0]["proposed_species"] != "Thalassia hemprichii":
        raise ValueError("Unexpected corrected original")
    if any(row["proposed_species"] != "Thalassia hemprichii" or row["source"] != CORRECTED_PATH
           for row in corrected_crops):
        raise ValueError("Unexpected corrected crops")

    counts = collections.Counter()
    selected = []
    validation_keys = []
    split_by_path = {row["path"]: row for row in split_photos}
    source_feature_hash = hashlib.sha256()
    with SOURCE_FEATURES.open("rb") as stream:
        for number, line in enumerate(stream, 1):
            source_feature_hash.update(line)
            row = json.loads(line)
            if not isinstance(row, dict) or len(row.get("features", [])) != FEATURE_COUNT:
                raise ValueError(f"Invalid feature row {number}")
            if row["split"] == "validation":
                plan = photo_plan.get(row["path"])
                expected = split_by_path.get(row["path"])
                if (row["kind"] != "original" or row["source"] != row["path"] or plan is None
                        or not plan["status"].startswith("retained") or expected is None
                        or row["species"] != expected["species"] or row["species"] != plan["proposed_species"]
                        or row["group"] != expected["group"] or row["split"] != expected["split"]):
                    raise ValueError(f"Invalid validation row: {row['path']}")
                validation_keys.append(row["path"])
                selected.append(row)
                counts["validation_originals"] += 1
            elif row["split"] == "train" and row["kind"] == "original":
                plan = photo_plan.get(row["path"])
                expected = split_by_path.get(row["path"])
                if plan is None or not plan["status"].startswith("retained") or expected is None:
                    continue
                if (row["source"] != row["path"] or row["species"] != expected["species"]
                        or row["group"] != expected["group"] or row["split"] != expected["split"]):
                    raise ValueError(f"Invalid training original: {row['path']}")
                row = {**row, "species": plan["proposed_species"]}
                selected.append(row)
                counts["training_originals"] += 1
            elif row["split"] == "train" and row["kind"] == "crop":
                plan = crop_plan.get(row["path"])
                if plan is None or not plan["status"].startswith("retained"):
                    continue
                source_plan = photo_plan.get(plan["source"])
                if source_plan is None or not source_plan["status"].startswith("retained"):
                    raise ValueError(f"Crop source is not retained: {row['path']}")
                if (row["source"] != plan["source"] or row["group"] != plan["group"]
                        or row["species"] != plan["species"] or row["split"] != "train"):
                    raise ValueError(f"Invalid retained crop: {row['path']}")
                row = {**row, "species": plan["proposed_species"]}
                selected.append(row)
                counts["training_crops"] += 1
            else:
                raise ValueError(f"Unexpected feature row: {row['split']}/{row['kind']}")
    if dict(counts) != EXPECTED_COUNTS:
        raise ValueError(f"Expected {EXPECTED_COUNTS}, found {dict(counts)}")
    if len(validation_keys) != 382 or len(set(validation_keys)) != 382:
        raise ValueError("Validation coverage is not 382 unique full photos")
    validation_fingerprint = fingerprint(sorted(validation_keys))
    phase4_config = read_json(PHASE4_RUN)
    if validation_fingerprint != phase4_config["validation_keys_sha256"]:
        raise ValueError("Candidate validation keys differ from the existing Phase 4 run")
    if sum(1 for row in split_photos if row["split"] == "test") != 471:
        raise ValueError("Reserved test count changed")
    after = proposal["checks"]["counts_before_and_after"]["after_proposed"]
    actual = collections.defaultdict(lambda: collections.Counter())
    for row in selected:
        entry = actual[row["species"]]
        if row["split"] == "train":
            entry["train_photos" if row["kind"] == "original" else "train_crops"] += 1
        elif row["split"] == "validation":
            entry["validation_photos"] += 1
    for species, expected in after.items():
        for field in ("train_photos", "train_crops", "validation_photos"):
            if actual[species][field] != expected[field]:
                raise ValueError(f"Count mismatch for {species} {field}")

    OUT.mkdir(parents=True, exist_ok=True)
    features_path = OUT / "candidate-features.jsonl"
    temporary = OUT / "candidate-features.jsonl.tmp"
    with temporary.open("w", encoding="utf-8", newline="\n") as writer:
        for row in selected:
            writer.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")
    temporary.replace(features_path)
    manifest = {
        "candidate": "MarineSee V2 readiness candidate, proposal only",
        "source_feature_file": str(SOURCE_FEATURES.relative_to(ROOT).as_posix()),
        "source_feature_sha256": source_feature_hash.hexdigest(),
        "proposal": str(PROPOSAL.relative_to(ROOT).as_posix()),
        "proposal_sha256": sha256(PROPOSAL),
        "split_sha256": sha256(SPLIT),
        "hold_sha256": sha256(HOLDS),
        "phase4_run_sha256": sha256(PHASE4_RUN),
        "candidate_feature_file": str(features_path.relative_to(ROOT).as_posix()),
        "candidate_feature_sha256": sha256(features_path),
        "validation_keys_sha256": validation_fingerprint,
        "counts": dict(counts),
        "held_training_photos": sorted((row["observation_id"], row["photo_id"]) for row in held_photos),
        "held_crops": len(held_crops),
        "corrected_original": {"path": CORRECTED_PATH, "from": "Enhalus acoroides",
                               "to": "Thalassia hemprichii", "photo_id": "661213811"},
        "corrected_crops": sorted(row["file"] for row in corrected_crops),
        "augmentation_provenance": augmentations,
        "reserved_test_photos_unchanged": 471,
    }
    (OUT / "candidate-manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"candidate rows {sum(counts.values())} {dict(counts)}")
    print(f"validation fingerprint {validation_fingerprint}")
    print(f"augmentations verified {augmentations['images']} from {augmentations['sources']} sources")


if __name__ == "__main__":
    main()

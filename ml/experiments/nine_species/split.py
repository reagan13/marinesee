"""Verify the pinned review data and allocate independent capture groups."""

import json
from collections import defaultdict
from pathlib import PurePosixPath

from ml.src.dataset_contract import STUDY_SPECIES

from .records import encode, sha256

MANIFEST_HASH = "66465dd1a06b7f84d57607d1db8b95275d0dec97c7736253ffd40d82f8706953"
HISTORICAL_HASH = "493bbf3d2279675df93d2e808e62c7db21e9e4bb29c9d8b9328c84acfe809cf8"
HISTORICAL_PATH = "ml/artifacts/candidates/phase-01/split_manifest.json"
REVIEW_PATH = "data/raw/nine-species-manifest.json"
SEED = 42
FOLD_COUNT = 2
PENDING_REASONS = {"photo_label_pending", "insufficient_photo_detail", "ambiguous_species"}


def group_index(rows, key):
    index = defaultdict(set)
    for row in rows:
        if row[key]:
            index[row[key]].add(row["group_id"])
    if any(len(groups) != 1 for groups in index.values()):
        raise ValueError(f"Capture groups split across {key} links")
    return {value: next(iter(groups)) for value, groups in index.items()}


def check_groups(manifest, historical):
    rows = manifest["photos"]
    by_path = {row["path"]: row for row in rows}
    if len(by_path) != len(rows) or set(manifest["summary"]) != set(STUDY_SPECIES):
        raise ValueError("Unexpected manifest paths or labels")
    observations = group_index(rows, "observation_id")
    sources = group_index(rows, "photo_id")
    hashes = group_index(rows, "image_sha256")
    review = manifest["manual_review"]
    for edge in review["manual_session_evidence"] + review["confirmed_links"]:
        if len({observations[obs] for obs in edge["observation_ids"]}) != 1:
            raise ValueError(f"Capture link spans groups: {edge['observation_ids']}")

    protected = set()
    official = [row for row in historical["files"] if row["split"] == "test"]
    marked = {row["path"] for row in rows if row["historical_phase_one_split"] == "test"}
    matched = set()
    official_observations = set()
    for row in official:
        path = f"assets/species/Seagrass/{row['rel_path']}"
        photo = by_path[path]
        if (photo["label"], photo["image_sha256"]) != (row["label_slug"], row["file_sha256"]):
            raise ValueError(f"Historical test metadata differs: {path}")
        matched.add(path)
        official_observations.add(photo["observation_id"])
        protected.update((observations[photo["observation_id"]], hashes[row["file_sha256"]]))
        if photo["photo_id"]:
            protected.add(sources[photo["photo_id"]])
    if matched != marked or (len(official), len(official_observations)) != (245, 229):
        raise ValueError("Historical official test membership differs")

    for pair, disposition in review["historical_pair_dispositions"].items():
        if disposition == "unresolved_protected_both_groups_blocked":
            protected.update(observations[obs] for obs in pair.split("/"))
    protected.update(row["group_id"] for row in rows if
                     "protected_test_or_unresolved_protected_link" in row["screen_reasons"])
    return protected


def label_quality(row):
    if (row["disposition"] != "review_candidate" or row["screen_reasons"]
            or row["qc"] != "passed" or row["label"] not in STUDY_SPECIES
            or row["license"] not in {"cc0", "cc-by", "cc-by-nc"}
            or not all(row[key] for key in ("exact_source_photo_found", "credit", "photo_id",
                                          "image_sha256", "source_photo"))):
        return None
    if row["benchmark_eligible"]:
        review = row["photo_label_review"]
        if (row["benchmark_reasons"] or review["decision"] != "supported_by_photo"
                or review["image_sha256"] != row["image_sha256"] or review["label"] != row["label"]):
            raise ValueError(f"Invalid photo clearance: {row['path']}")
        return "cleared"
    reasons = set(row["benchmark_reasons"])
    if reasons and reasons <= PENDING_REASONS:
        return "weak_source_label"
    return None


def pick_roles(cleared_groups):
    ordered = sorted(cleared_groups, key=lambda group: sha256(f"{SEED}/{group}".encode()))
    roles = {}
    if len(ordered) >= 3:
        roles[ordered.pop(0)] = "test"
    if len(ordered) >= FOLD_COUNT:
        for i, group in enumerate(ordered):
            roles[group] = f"validation_{i % FOLD_COUNT}"
    return roles


def support_by_species(rows):
    support = {}
    for label in STUDY_SPECIES:
        items = [row for row in rows if row["label"] == label]
        support[label] = {}
        for role in ("development", "validation_0", "validation_1", "test"):
            selected = evaluation_rows(items, role) if role != "development" else training_rows(items)
            support[label][role] = {
                "photos": len(selected),
                "groups": len({row["group_id"] for row in selected}),
                "cleared_photos": sum(row["quality"] == "cleared" for row in selected),
            }
    return support


def evaluation_rows(rows, role):
    return [row for row in rows if row["role"] == role and row["quality"] == "cleared"]


def training_rows(rows, fold=None):
    excluded = {"test", f"validation_{fold}"}
    return [row for row in rows if row["role"] not in excluded]


def verify_partitions(rows):
    roles = defaultdict(set)
    for row in rows:
        roles[row["group_id"]].add(row["role"])
    if any(len(group_roles) != 1 for group_roles in roles.values()):
        raise ValueError("A capture group was assigned to multiple partitions")
    for fold in (None, *range(FOLD_COUNT)):
        if {row["label"] for row in training_rows(rows, fold)} != set(STUDY_SPECIES):
            raise ValueError(f"Development training is missing a study label in fold {fold}")


def read_fixed(path, expected):
    data = path.read_bytes()
    if sha256(data) != expected:
        raise ValueError(f"Fixed manifest digest mismatch: {path}")
    return json.loads(data)


def build_split(manifest_path, historical_path):
    manifest = read_fixed(manifest_path, MANIFEST_HASH)
    # Git stores the historical JSON with LF. Its recorded checkout hash uses CRLF.
    historical = historical_path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if sha256(historical) != HISTORICAL_HASH:
        raise ValueError(f"Fixed manifest digest mismatch: {historical_path}")
    protected = check_groups(manifest, json.loads(historical))
    rows = []
    group_labels = defaultdict(set)
    cleared = defaultdict(set)
    for row in manifest["photos"]:
        quality = label_quality(row)
        group = row["group_id"]
        if quality is None or group in protected:
            continue
        group_labels[group].add(row["label"])
        if quality == "cleared":
            cleared[row["label"]].add(group)
        rows.append({key: row[key] for key in ("path", "image_sha256", "label", "group_id")}
                    | {"quality": quality})
    if any(len(labels) != 1 for labels in group_labels.values()):
        raise ValueError("Eligible photos from one group have conflicting labels")
    roles = {group: role for label in STUDY_SPECIES for group, role in pick_roles(cleared[label]).items()}
    for row in rows:
        row["role"] = roles.get(row["group_id"], "train_only")
        path = PurePosixPath(row["path"])
        if path.is_absolute() or ".." in path.parts or ":" in row["path"] or "\\" in row["path"]:
            raise ValueError(f"Unsafe photo path: {path}")
    verify_partitions(rows)
    report = {
        "review_manifest_sha256": MANIFEST_HASH,
        "historical_manifest_sha256": HISTORICAL_HASH,
        "historical_test_photos_checked_by_metadata": 245,
        "historical_test_observations_checked_by_metadata": 229,
        "excluded_protected_groups": len(protected),
        "allocation_seed": SEED,
        "support": support_by_species(rows),
    }
    split = report | {"rows": rows}
    return split | {"split_sha256": sha256(encode(split))}

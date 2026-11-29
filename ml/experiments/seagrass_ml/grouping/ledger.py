"""Build a draft observation ledger from historical records and local CSV metadata."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

MANIFEST_FILE_SHA256 = "493bbf3d2279675df93d2e808e62c7db21e9e4bb29c9d8b9328c84acfe809cf8"
PHOTO_NAME = re.compile(r"([0-9]+)_([0-9]+)_inat\.[A-Za-z0-9]+")
ELIGIBLE = frozenset({"selected", "capped"})
EXCLUDED = frozenset({"habitat", "duplicate", "too_small", "low_contrast", "unreadable"})
PARTITIONS = frozenset({"train", "val", "test"})


def _metadata(data_root, folders):
    index = {}
    digests = {}
    for folder in sorted(folders):
        relative = f"{folder}/metadata.csv"
        raw = (data_root / relative).read_bytes()
        digests[relative] = hashlib.sha256(raw).hexdigest()
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
        required = {"file", "observation", "photo_index", "source"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"Missing metadata columns in {relative}")
        for row in reader:
            key = (folder, row["file"])
            index.setdefault(key, []).append(row)
    return index, digests


def _relative_path(value):
    path = PurePosixPath(value)
    if len(path.parts) != 3 or path.is_absolute() or ".." in path.parts or path.as_posix() != value:
        raise ValueError(f"Invalid manifest relative path: {value}")
    if any(":" in part or chr(92) in part for part in path.parts):
        raise ValueError(f"Invalid manifest relative path: {value}")
    return path


def _photo(row, path, index, species):
    folder, source, filename = path.parts
    match = PHOTO_NAME.fullmatch(filename)
    matches = index.get((folder, filename), [])
    if len(matches) != 1 or not match:
        raise ValueError(f"Expected one matching metadata record for {path}")
    info = matches[0]
    observation, photo = match.groups()
    if (info["observation"], info["photo_index"], info["source"]) != (observation, photo, source):
        raise ValueError(f"Metadata and filename/source disagree for {path}")
    if source != "inaturalist" or row["source_folder"] != source:
        raise ValueError(f"Unexpected source for {path}")
    decision = row["decision"]
    split = row["split"]
    if decision not in ELIGIBLE | EXCLUDED:
        raise ValueError(f"Unknown historical decision for {path}: {decision}")
    if (decision == "selected" and split not in PARTITIONS) or (decision != "selected" and split is not None):
        raise ValueError(f"Inconsistent historical split for {path}")
    if row["label_slug"] not in species or not re.fullmatch(r"[a-f0-9]{64}", row["file_sha256"]):
        raise ValueError(f"Invalid label or recorded image hash for {path}")
    return {
        "observation_id": observation,
        "photo_index": photo,
        "rel_path": path.as_posix(),
        "source": source,
        "label": row["label_slug"],
        "recorded_image_sha256": row["file_sha256"],
        "historical_decision": decision,
        "historical_split": split,
        "historical_qc_reason": row["qc_reason_raw"],
        "historical_habitat_waived": row["waived_habitat"],
        "draft_eligible": decision in ELIGIBLE,
        "metadata": {key: info.get(key) for key in ("url", "quality_grade", "license")},
    }


def _observations(photos):
    grouped = defaultdict(list)
    identities = set()
    for photo in photos:
        key = (photo["observation_id"], photo["photo_index"])
        if key in identities:
            raise ValueError(f"Repeated observation/photo identity: {key}")
        identities.add(key)
        grouped[key[0]].append(photo)
    observations = []
    for observation, items in sorted(grouped.items()):
        labels = sorted({item["label"] for item in items})
        if len(labels) != 1:
            raise ValueError(f"Conflicting labels for observation {observation}: {labels}")
        eligible = sum(item["draft_eligible"] for item in items)
        observations.append({
            "observation_id": observation,
            "label": labels[0],
            "historical_splits": sorted({item["historical_split"] for item in items if item["historical_split"]}),
            "draft_selected": eligible > 0,
            "eligible_images": eligible,
            "photos": items,
        })
    return observations


def _exact_duplicates(photos):
    by_hash = defaultdict(list)
    for photo in photos:
        by_hash[photo["recorded_image_sha256"]].append(photo)
    clusters = []
    for digest, items in sorted(by_hash.items()):
        retained = [item["rel_path"] for item in items if item["draft_eligible"]]
        dropped = [item for item in items if item["historical_decision"] == "duplicate"]
        if len(retained) > 1 or (dropped and len(retained) != 1):
            raise ValueError(f"Inconsistent recorded exact-duplicate decisions for {digest}")
        if len(items) < 2:
            continue
        labels = sorted({item["label"] for item in items})
        clusters.append({
            "recorded_image_sha256": digest,
            "paths": [item["rel_path"] for item in items],
            "observation_ids": sorted({item["observation_id"] for item in items}),
            "labels": labels,
            "historical_eligible_representative": next(iter(retained), None),
            "review_required": len(labels) > 1,
        })
    return clusters


def _near_duplicate_candidates(audit_path, photos):
    raw = audit_path.read_bytes()
    report = json.loads(raw)
    selected = {photo["rel_path"]: photo for photo in photos if photo["historical_split"]}
    if report["threshold_hamming"] != 8 or report["selected_images_audited"] != len(selected):
        raise ValueError("Historical dHash report does not match the manifest scope")
    candidates = []
    for group in report["groups"]:
        members = [selected[item["rel_path"]] for item in group["items"]]
        if any(photo["recorded_image_sha256"] != item["file_sha256"]
               for photo, item in zip(members, group["items"])):
            raise ValueError("Historical dHash report contains a mismatched image hash")
        observations = sorted({photo["observation_id"] for photo in members})
        if len(observations) > 1:
            candidates.append({
                "observation_ids": observations,
                "paths": sorted(photo["rel_path"] for photo in members),
                "labels": sorted({photo["label"] for photo in members}),
                "contains_historical_test_image": any(photo["historical_split"] == "test" for photo in members),
                "disposition": "pending_adjudication",
            })
    candidates.sort(key=lambda item: item["paths"])
    return hashlib.sha256(raw).hexdigest(), candidates


def build_ledger(manifest, data_root: Path, audit_path: Path):
    paths = [(_relative_path(row["rel_path"]), row) for row in manifest["files"]]
    paths.sort(key=lambda item: item[0].as_posix())
    if len({path for path, _ in paths}) != len(paths):
        raise ValueError("Repeated manifest path")
    index, metadata_digests = _metadata(data_root, {path.parts[0] for path, _ in paths})
    species = set(manifest["species"])
    photos = [_photo(row, path, index, species) for path, row in paths]
    observations = _observations(photos)
    exact = _exact_duplicates(photos)
    audit_digest, near = _near_duplicate_candidates(audit_path, photos)
    historical_rows = [obs for obs in observations if obs["historical_splits"]]
    crossing = [obs for obs in historical_rows if len(obs["historical_splits"]) > 1]
    summary = {
        "manifest_rows": len(photos),
        "historical_decisions": dict(Counter(photo["historical_decision"] for photo in photos)),
        "historical_selected_observations": len(historical_rows),
        "historical_cross_partition_observations": len(crossing),
        "historical_images_of_cross_partition_observations": sum(
            bool(photo["historical_split"]) for obs in crossing for photo in obs["photos"]
        ),
        "historical_test_observations": sum("test" in obs["historical_splits"] for obs in historical_rows),
        "draft_eligible_images": sum(obs["eligible_images"] for obs in observations),
        "draft_selected_observations": sum(obs["draft_selected"] for obs in observations),
        "draft_by_class": {
            label: {
                "images": sum(obs["eligible_images"] for obs in observations if obs["label"] == label),
                "observations": sum(obs["draft_selected"] for obs in observations if obs["label"] == label),
            }
            for label in sorted(species)
        },
        "recorded_exact_duplicate_clusters": len(exact),
        "cross_label_exact_clusters_pending_review": sum(item["review_required"] for item in exact),
        "cross_observation_dhash_groups_pending_adjudication": len(near),
    }
    header = manifest["counts"]
    for observed, expected in (
        (summary["manifest_rows"], header["listed"]),
        (summary["draft_eligible_images"], header["kept_after_dedup"]),
        (summary["historical_decisions"].get("selected", 0), header["after_cap"]),
        (summary["historical_decisions"].get("duplicate", 0), header["duplicates_dropped"]),
    ):
        if observed != expected:
            raise ValueError(f"Manifest counts disagree with rows: {observed} != {expected}")
    for split in sorted(PARTITIONS):
        if sum(photo["historical_split"] == split for photo in photos) != header[split]:
            raise ValueError(f"Manifest count disagrees with rows for {split}")
    ledger = {
        "schema_version": "1.0",
        "status": "draft_historical_eligibility",
        "inputs": {
            "manifest_sha256": manifest["manifest_sha256"],
            "split_fingerprint": manifest["split_fingerprint"],
            "metadata_sha256": metadata_digests,
            "historical_dhash_report_sha256": audit_digest,
        },
        "scope": {
            "eligibility": "historical decisions with the per-image cap removed",
            "exposure": "historical Phase 1 manifest partitions only",
            "image_bytes_verified": False,
            "duplicate_decisions_final": False,
        },
        "summary": summary,
        "observations": observations,
        "exact_duplicate_clusters": exact,
        "historical_dhash_candidates": near,
    }
    return ledger


def load_draft(manifest_path: Path, data_root: Path | None, audit_path: Path):
    raw = manifest_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != MANIFEST_FILE_SHA256:
        raise ValueError("Historical manifest file hash mismatch")
    manifest = json.loads(raw)
    ledger = build_ledger(manifest, data_root or Path(manifest["data_root"]), audit_path)
    ledger["inputs"]["manifest_file_sha256"] = digest
    canonical = json.dumps(ledger, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return {**ledger, "ledger_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest()}

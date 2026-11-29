"""Deterministic Phase 1 split manifest.

The manifest reimplements the shared waiver/dedup/cap/split order so every
source image carries its own decision. `manifest_sha256` binds the absolute
data root; `split_fingerprint` binds only the portable split definition.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from ml.src.dataset_contract import (
    SPLIT_SEED,
    TRAIN_VARIANT,
    TRAINABLE_SPECIES,
)
from ml.src.preprocess import (
    HABITAT_MAX_PLANT_FRACTION,
    HABITAT_SKY_FRACTION,
    MIN_KEPT_PER_CLASS,
    cap_per_class,
    list_labeled_images,
    qc_path,
)
from ml.src.select_frames import drop_exact_duplicates
from ml.src.split import split_labels

from .hashing import canonical_json_sha256, relpath_posix, sha256_file, write_json


def _frame_reason(path: Path) -> str | None:
    return qc_path(path)


def build_manifest(
    root: Path,
    *,
    species: tuple[str, ...] = TRAINABLE_SPECIES,
    variant: str = TRAIN_VARIANT,
    max_per_class: int | None = 400,
    seed: int = SPLIT_SEED,
    progress: bool = False,
) -> dict[str, Any]:
    """Build deterministic manifest with per-file decisions matching shared pipeline."""
    root = root.resolve()
    listed_pairs = list_labeled_images(root, species=species, variant=variant)
    # listed_pairs order comes from shared lister; keep it for QC/waiver iteration.

    rows: list[dict[str, Any]] = []
    total = len(listed_pairs)
    for index, (path, slug) in enumerate(listed_pairs, start=1):
        p = Path(path).resolve()
        rel = relpath_posix(p, root)
        source_folder = p.parent.name
        rows.append(
            {
                "path": path,
                "rel_path": rel,
                "label_slug": slug,
                "source_folder": source_folder,
                "file_sha256": sha256_file(p),
                "qc_reason": _frame_reason(path),
                "waived": False,
            }
        )
        if progress and (index % 250 == 0 or index == total):
            print(f"manifest qc {index}/{total}", flush=True)

    # Habitat waiver logic mirrors select_frames.select_leaf_frames
    by_slug: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_slug.setdefault(row["label_slug"], []).append(row)
    waived_slugs: list[str] = []
    for slug in sorted(by_slug):
        slug_rows = by_slug[slug]
        kept_n = sum(1 for r in slug_rows if r["qc_reason"] is None)
        if kept_n >= MIN_KEPT_PER_CLASS:
            continue
        habitat_rows = [r for r in slug_rows if r["qc_reason"] == "habitat"]
        if not habitat_rows:
            continue
        for r in habitat_rows:
            r["qc_reason"] = None
            r["waived"] = True
        waived_slugs.append(slug)

    # Dedup among passing in same effective form as select_frames: pass (path, slug)
    passing = [(r["path"], r["label_slug"]) for r in rows if r["qc_reason"] is None]
    dedup_kept, duplicates_dropped = drop_exact_duplicates(passing)
    dedup_kept_set = {str(Path(p).resolve()) for p, _ in dedup_kept}

    for r in rows:
        key = str(Path(r["path"]).resolve())
        if r["qc_reason"] is not None:
            r["decision"] = r["qc_reason"]
            r["split"] = None
        elif key not in dedup_kept_set:
            r["decision"] = "duplicate"
            r["split"] = None
        else:
            r["decision"] = "kept_pre_cap"
            r["split"] = None

    # Cap and split on dedup-kept list (same order as drop_exact_duplicates returns)
    capped_pairs = cap_per_class(dedup_kept, max_per_class, seed=seed)
    capped_set = {str(Path(p).resolve()) for p, _ in capped_pairs}
    for r in rows:
        if r["decision"] == "kept_pre_cap":
            key = str(Path(r["path"]).resolve())
            if key not in capped_set:
                r["decision"] = "capped"
                r["split"] = None

    train_p, val_p, test_p, train_y, val_y, test_y = split_labels(
        [path for path, _ in capped_pairs],
        [slug for _, slug in capped_pairs],
        seed=seed,
    )
    split_map = {}
    for p in train_p:
        split_map[str(Path(p).resolve())] = "train"
    for p in val_p:
        split_map[str(Path(p).resolve())] = "val"
    for p in test_p:
        split_map[str(Path(p).resolve())] = "test"
    for r in rows:
        key = str(Path(r["path"]).resolve())
        if key in split_map:
            r["decision"] = "selected"
            r["split"] = split_map[key]

    # Sanity counts
    listed_counts = Counter(r["label_slug"] for r in rows)
    kept_counts = Counter(r["label_slug"] for r in rows if r["decision"] == "selected")
    # Match select_frames: by_slug_kept counts dedup survivors before the cap;
    # by_slug_selected_after_cap_split counts the train/val/test selection.
    dedup_kept_counts = Counter(r["label_slug"] for r in rows if r["decision"] in ("selected", "capped"))
    split_counts = {
        "train": sum(1 for r in rows if r["split"] == "train"),
        "val": sum(1 for r in rows if r["split"] == "val"),
        "test": sum(1 for r in rows if r["split"] == "test"),
    }

    manifest_rows = []
    for r in sorted(rows, key=lambda x: x["rel_path"]):
        # Waiver clears qc_reason to None, so keep the pre-waiver QC value for
        # survivors and use the drop decision for skipped files. This field is
        # audit-only; `decision` remains the authoritative per-file outcome.
        qc_reason_raw = (
            r["qc_reason"]
            if r["decision"] in ("duplicate", "capped", "selected")
            else r["decision"]
        )
        manifest_rows.append(
            {
                "rel_path": r["rel_path"],
                "file_sha256": r["file_sha256"],
                "label_slug": r["label_slug"],
                "split": r["split"],
                "source_folder": r["source_folder"],
                "decision": r["decision"],
                "qc_reason_raw": qc_reason_raw,
                "waived_habitat": bool(r["waived"]),
            }
        )

    manifest = {
        "schema_version": "1.0",
        "data_root": str(root),
        "variant": variant,
        "species": list(species),
        "max_per_class": max_per_class,
        "seed": seed,
        "habitat_sky_fraction": HABITAT_SKY_FRACTION,
        "habitat_max_plant_fraction": HABITAT_MAX_PLANT_FRACTION,
        "min_kept_per_class": MIN_KEPT_PER_CLASS,
        "counts": {
            "listed": len(rows),
            "kept_after_dedup": len(dedup_kept),
            "duplicates_dropped": duplicates_dropped,
            "after_cap": len(capped_pairs),
            "train": split_counts["train"],
            "val": split_counts["val"],
            "test": split_counts["test"],
            "by_slug_listed": {k: int(v) for k, v in sorted(listed_counts.items())},
            "by_slug_kept_after_dedup": {k: int(v) for k, v in sorted(dedup_kept_counts.items())},
            "by_slug_selected_after_cap_split": {k: int(v) for k, v in sorted(kept_counts.items())},
            "habitat_waived_slugs": waived_slugs,
        },
        "files": manifest_rows,
    }
    manifest_hash = canonical_json_sha256(manifest)
    manifest["manifest_sha256"] = manifest_hash
    # Added only after manifest_sha256 is frozen: the saved hash must stay
    # 6c0734... and the fingerprint must not depend on the absolute data_root.
    portable = {
        key: manifest[key]
        for key in (
            "schema_version",
            "variant",
            "species",
            "max_per_class",
            "seed",
            "counts",
            "files",
        )
    }
    manifest["split_fingerprint"] = canonical_json_sha256(portable)
    return manifest


def write_manifest(manifest: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "split_manifest.json"
    hash_path = out_dir / "manifest_sha256.txt"
    write_json(manifest_path, manifest)
    hash_path.write_text(manifest["manifest_sha256"] + "\n", encoding="utf-8")
    return manifest_path, hash_path

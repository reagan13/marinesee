"""Frozen-manifest binding and Phase 1 ordering replay.

Split MEMBERSHIP comes from the frozen Phase 1 manifest and is asserted equal to
a deterministic ordering replay. The replay only recovers the per-file order
Phase 1 used for augmentation; it never chooses new membership and never opens a
test image.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.model_selection import train_test_split

from . import config


def abs_path(data_root: Path, rel_path: str) -> Path:
    return (data_root / rel_path).resolve()


def _rel_key(data_root: Path, path: Path) -> str:
    return Path(path).resolve().relative_to(data_root.resolve()).as_posix().lower()


def _replay_cap_order(pairs: list[tuple[Path, str]], max_per_class: int, seed: int):
    """Local replay of the documented cap order (not the shared cap function)."""
    by_class: dict[str, list[tuple[Path, str]]] = {}
    for pair in pairs:
        by_class.setdefault(pair[1], []).append(pair)
    rng = np.random.default_rng(seed)
    out: list[tuple[Path, str]] = []
    for items in by_class.values():
        if len(items) > max_per_class:
            pick = rng.choice(len(items), size=max_per_class, replace=False)
            items = [items[int(i)] for i in pick]
        out.extend(items)
    return out


def _replay_split_order(
    manifest: dict[str, Any], data_root: Path, seed: int, max_per_class: int
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Recover the deterministic Phase 1 train/val order used for augmentation."""
    ranked = [r for r in manifest["files"] if r["decision"] in ("selected", "capped")]
    ranked.sort(key=lambda r: (r["label_slug"], str(abs_path(data_root, r["rel_path"])).lower()))
    pairs = [(abs_path(data_root, r["rel_path"]), r["label_slug"]) for r in ranked]
    capped = _replay_cap_order(pairs, max_per_class, seed)
    items = [p for p, _ in capped]
    labels = [s for _, s in capped]
    temp_items, _test_items, temp_y, _test_y = train_test_split(
        items, labels, test_size=0.15, stratify=labels, random_state=seed
    )
    train_items, val_items, _train_y, _val_y = train_test_split(
        temp_items, temp_y, test_size=0.15 / 0.85, stratify=temp_y, random_state=seed
    )
    by_rel = {r["rel_path"].lower(): r for r in manifest["files"]}
    train_rows = [by_rel[_rel_key(data_root, p)] for p in train_items]
    val_rows = [by_rel[_rel_key(data_root, p)] for p in val_items]
    return train_rows, val_rows


def bind_manifest(manifest_path: Path, data_root: Path) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    observed_hash = manifest.get("manifest_sha256", "")
    observed_fp = manifest.get("split_fingerprint", "")
    if observed_hash != config.EXPECTED_MANIFEST_SHA256:
        raise RuntimeError(f"manifest hash mismatch: {observed_hash}")
    if observed_fp != config.EXPECTED_SPLIT_FINGERPRINT:
        raise RuntimeError(f"split fingerprint mismatch: {observed_fp}")

    selected = [r for r in manifest["files"] if r["decision"] == "selected"]
    manifest_train = {r["rel_path"].lower() for r in selected if r["split"] == "train"}
    manifest_val = {r["rel_path"].lower() for r in selected if r["split"] == "val"}
    test_rows = [r for r in selected if r["split"] == "test"]

    train_rows, val_rows = _replay_split_order(
        manifest, data_root, config.SEED, config.MAX_PER_CLASS
    )
    replay_train = {r["rel_path"].lower() for r in train_rows}
    replay_val = {r["rel_path"].lower() for r in val_rows}
    if replay_train != manifest_train or replay_val != manifest_val:
        raise RuntimeError("ordering replay changed split membership; refusing to proceed")

    counts_train = Counter(r["label_slug"] for r in train_rows)
    counts_val = Counter(r["label_slug"] for r in val_rows)
    counts_test = Counter(r["label_slug"] for r in test_rows)
    if len(train_rows) != config.EXPECTED_COUNTS["train_real"]:
        raise RuntimeError(f"train count {len(train_rows)} != {config.EXPECTED_COUNTS['train_real']}")
    if len(val_rows) != config.EXPECTED_COUNTS["val"]:
        raise RuntimeError(f"val count {len(val_rows)} != {config.EXPECTED_COUNTS['val']}")
    if len(test_rows) != config.EXPECTED_COUNTS["test"]:
        raise RuntimeError(f"test count {len(test_rows)} != {config.EXPECTED_COUNTS['test']}")

    return {
        "manifest": manifest,
        "manifest_path": str(manifest_path),
        "data_root": str(data_root),
        "train_rows": train_rows,
        "val_rows": val_rows,
        "test_rows": test_rows,
        "train_by_class": dict(sorted(counts_train.items())),
        "val_by_class": dict(sorted(counts_val.items())),
        "test_by_class": dict(sorted(counts_test.items())),
        "counts": {
            "listed": manifest["counts"]["listed"],
            "kept_after_dedup": manifest["counts"]["kept_after_dedup"],
            "duplicates_dropped": manifest["counts"]["duplicates_dropped"],
            "after_cap": manifest["counts"]["after_cap"],
            "train": len(train_rows),
            "val": len(val_rows),
            "test": len(test_rows),
        },
        "order_replay": {
            "used": True,
            "purpose": "recover Phase 1 train order so base augmentation reproduces exactly",
            "membership_authority": "frozen manifest",
            "membership_match": True,
        },
        "test_rows_counted": len(test_rows),
        "test_rows_loaded": 0,
    }

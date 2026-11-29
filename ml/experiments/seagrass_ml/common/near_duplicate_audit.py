"""Near-duplicate audit (report only). Uses perceptual dHash (PIL resize+grayscale) on prepared images.

Does NOT change splits. Reports groups that span splits and exact-byte duplicate groups if any remain.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from ml.src.preprocess import load_prepared  # noqa: E402
from ml.experiments.seagrass_ml.common.hashing import write_json  # noqa: E402


def dhash_uint64(rgb: np.ndarray, hash_size: int = 8) -> int:
    # rgb uint8 HxWx3
    img = Image.fromarray(rgb).convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = np.asarray(img, dtype=np.int16)
    diff = pixels[:, 1:] > pixels[:, :-1]
    bits = 0
    for v in diff.flatten():
        bits = (bits << 1) | int(bool(v))
    return bits


def hamming(a: int, b: int) -> int:
    return int((a ^ b).bit_count())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--extra-out", type=Path, nargs="*", default=[], help="Additional copies of the report")
    parser.add_argument("--threshold", type=int, default=0, help="Hamming distance <= threshold grouped as near-duplicate (0=exact hash)")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    root = Path(manifest["data_root"])
    selected = [f for f in manifest["files"] if f["decision"] == "selected"]
    # compute hashes
    by_hash: dict[int, list[dict]] = defaultdict(list)
    for i, f in enumerate(selected, 1):
        p = root / f["rel_path"]
        try:
            rgb = load_prepared(p)
            h = dhash_uint64(rgb)
        except Exception as e:
            h = -1
            f = {**f, "hash_error": str(e)}
        by_hash[h].append({**f, "dhash": str(h)})
        if i % 200 == 0 or i == len(selected):
            print(f"dhash {i}/{len(selected)}", flush=True)

    groups = []
    cross_split_groups = 0
    cross_split_pairs = 0
    if args.threshold == 0:
        for h, items in by_hash.items():
            if h == -1 or len(items) < 2:
                continue
            splits = sorted({x["split"] for x in items})
            labels = sorted({x["label_slug"] for x in items})
            cross = len(splits) > 1
            if cross:
                cross_split_groups += 1
                cross_split_pairs += len(items)
            groups.append({
                "dhash": str(h),
                "size": len(items),
                "splits": splits,
                "labels": labels,
                "cross_split": cross,
                "items": [{"rel_path": x["rel_path"], "split": x["split"], "label_slug": x["label_slug"], "file_sha256": x["file_sha256"]} for x in items],
            })
    else:
        # simple O(n^2) on selected (1632) is cheap enough
        items = []
        for h, lst in by_hash.items():
            for x in lst:
                x["_dh"] = int(x["dhash"]) if x["dhash"] != "-1" else -1
                items.append(x)
        used = [False] * len(items)
        for i in range(len(items)):
            if used[i] or items[i]["_dh"] == -1:
                continue
            group = [i]
            used[i] = True
            for j in range(i + 1, len(items)):
                if used[j] or items[j]["_dh"] == -1:
                    continue
                if hamming(items[i]["_dh"], items[j]["_dh"]) <= args.threshold:
                    group.append(j)
                    used[j] = True
            if len(group) > 1:
                gitems = [items[k] for k in group]
                splits = sorted({x["split"] for x in gitems})
                labels = sorted({x["label_slug"] for x in gitems})
                cross = len(splits) > 1
                if cross:
                    cross_split_groups += 1
                    cross_split_pairs += len(gitems)
                groups.append({
                    "size": len(gitems),
                    "splits": splits,
                    "labels": labels,
                    "cross_split": cross,
                    "items": [{"rel_path": x["rel_path"], "split": x["split"], "label_slug": x["label_slug"], "file_sha256": x["file_sha256"], "dhash": x["dhash"]} for x in gitems],
                })

    groups.sort(key=lambda g: (-int(g.get("cross_split", False)), -g["size"]))
    report = {
        "method": "dHash (PIL 9x8 grayscale difference, on load_prepared output)",
        "threshold_hamming": args.threshold,
        "selected_images_audited": len(selected),
        "groups_found": len(groups),
        "cross_split_groups": cross_split_groups,
        "items_in_cross_split_groups": cross_split_pairs,
        "same_label_groups": sum(1 for g in groups if len(g["labels"]) == 1),
        "cross_label_groups": sum(1 for g in groups if len(g["labels"]) > 1),
        "groups": groups[:200],
        "groups_truncated": max(0, len(groups) - 200),
        "manifest_sha256": manifest.get("manifest_sha256"),
        "split_fingerprint": manifest.get("split_fingerprint"),
        "audited_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_manifest": str(args.manifest),
        "decision_reference": "D-003",
        "note": "Report only. No split changed. Cross-split groups are leakage candidates; D-003 remains open until a group-aware split is approved.",
    }
    for path in (args.out, *args.extra_out):
        write_json(path, report)
    print(json.dumps({k: v for k, v in report.items() if k != "groups"}, indent=2))


if __name__ == "__main__":
    main()

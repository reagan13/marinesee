from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from pathlib import Path

import cv2
import numpy as np

from opencv_batch_render import render_batch_sheet
from opencv_crop_proposals import propose_boxes
from opencv_pilot_render import create_render_invoker

REPO = Path(__file__).resolve().parents[2]
V2 = REPO / "version-2"
BATCH_ROOT = V2 / "data/processed/phase-3/opencv-batch"
RENDERER = V2 / "src/render-crop-sheet.ps1"
PROPOSAL_FIELDS = [
    "id",
    "source",
    "species",
    "observation_group",
    "x",
    "y",
    "width",
    "height",
    "proposal_method",
    "status",
    "score",
    "crop_file",
    "sheet_file",
]
RESULT_FIELDS = ["id", "source", "outcome", "boxes", "reason", "sheet_file"]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_rows(path: Path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def append_row(path: Path, fields, row) -> None:
    empty = not path.exists() or path.stat().st_size == 0
    with path.open("a", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        if empty:
            writer.writeheader()
        writer.writerow(row)


def rewrite_rows(path: Path, fields, rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def process_row(row, output: Path, render_script: Path):
    source_path = REPO / row["source"]
    if not source_path.is_file():
        return [], {"id": row["id"], "source": row["source"], "outcome": "unreadable", "boxes": 0, "reason": "source file missing", "sheet_file": ""}
    if sha256(source_path) != row["sha256"]:
        return [], {"id": row["id"], "source": row["source"], "outcome": "error", "boxes": 0, "reason": "sha256 mismatch", "sheet_file": ""}
    image = cv2.imread(str(source_path), cv2.IMREAD_COLOR)
    if image is None:
        return [], {"id": row["id"], "source": row["source"], "outcome": "unreadable", "boxes": 0, "reason": "cv2 could not decode original", "sheet_file": ""}
    height, width = image.shape[:2]
    proposals = propose_boxes(image)
    for proposal in proposals:
        if (
            proposal["x"] < 0
            or proposal["y"] < 0
            or proposal["x"] + proposal["width"] > width
            or proposal["y"] + proposal["height"] > height
        ):
            raise ValueError(f"proposal outside decoded original: {row['source']}")
    if not proposals:
        return [], {"id": row["id"], "source": row["source"], "outcome": "no-candidate", "boxes": 0, "reason": "no plant-focused candidate passed scoring", "sheet_file": ""}

    crops = []
    records = []
    crop_dir = output / "crops"
    crop_dir.mkdir(parents=True, exist_ok=True)
    for index, proposal in enumerate(proposals, start=1):
        x, y, w, h = proposal["x"], proposal["y"], proposal["width"], proposal["height"]
        name = f"{row['id']}-proposal{index:02d}.png"
        crop_path = crop_dir / name
        pixels = image[y : y + h, x : x + w]
        if not cv2.imwrite(str(crop_path), pixels):
            raise RuntimeError(f"cannot write crop {crop_path}")
        saved = cv2.imread(str(crop_path))
        if saved is None or not np.array_equal(saved, pixels):
            raise ValueError(f"crop pixel mismatch {crop_path}")
        crops.append({"file": f"crops/{name}", "number": index, "bounds": [x, y, w, h]})
        records.append(
            {
                "id": row["id"],
                "source": row["source"],
                "species": row["species"],
                "observation_group": row["observation_group"],
                "x": x,
                "y": y,
                "width": w,
                "height": h,
                "proposal_method": proposal["method"],
                "status": "proposed",
                "score": proposal["score"],
                "crop_file": f"crops/{name}",
                "sheet_file": f"{row['id']}-review.jpg",
            }
        )
    sheet = render_batch_sheet(render_script, REPO, row, output, crops)
    return records, {"id": row["id"], "source": row["source"], "outcome": "proposed", "boxes": len(records), "reason": "", "sheet_file": sheet.name}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--worklist", type=Path, required=True)
    parser.add_argument("--species", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    worklist = args.worklist.resolve()
    output = args.output.resolve()
    if BATCH_ROOT.resolve() not in output.parents:
        raise SystemExit(f"output must be inside {BATCH_ROOT}")
    rows = read_rows(worklist)
    if not rows:
        raise SystemExit(f"empty worklist: {worklist}")
    mismatched = [row["source"] for row in rows if row["species"] != args.species]
    if mismatched:
        raise SystemExit(f"worklist species mismatch: {mismatched[:3]}")
    output.mkdir(parents=True, exist_ok=True)
    render_script = output / "invoke-existing-renderer.ps1"
    create_render_invoker(render_script, RENDERER)

    proposals_path = output / "proposals.csv"
    results_path = output / "results.csv"
    completed = {row["source"] for row in read_rows(results_path)}
    kept = [row for row in read_rows(proposals_path) if row["source"] in completed]
    rewrite_rows(proposals_path, PROPOSAL_FIELDS, kept)

    started = time.perf_counter()
    counts = {"attempted": 0, "proposed": 0, "no_candidate": 0, "unreadable": 0, "error": 0}
    timings = []
    for row in rows:
        if row["source"] in completed:
            continue
        counts["attempted"] += 1
        photo_started = time.perf_counter()
        try:
            records, result = process_row(row, output, render_script)
            for record in records:
                append_row(proposals_path, PROPOSAL_FIELDS, record)
        except Exception as exc:
            result = {"id": row["id"], "source": row["source"], "outcome": "error", "boxes": 0, "reason": f"{type(exc).__name__}: {exc}", "sheet_file": ""}
        append_row(results_path, RESULT_FIELDS, result)
        outcome = result["outcome"]
        counts[{"proposed": "proposed", "no-candidate": "no_candidate", "unreadable": "unreadable", "error": "error"}[outcome]] += 1
        timings.append(time.perf_counter() - photo_started)

    summary = {
        "species": args.species,
        "worklist": str(worklist),
        "output": str(output),
        "worklist_rows": len(rows),
        "previously_completed": len(completed),
        "counts": counts,
        "runtime_seconds": round(time.perf_counter() - started, 3),
        "mean_seconds_per_attempt": round(sum(timings) / len(timings), 3) if timings else 0,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

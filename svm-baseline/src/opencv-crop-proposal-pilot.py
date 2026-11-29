from __future__ import annotations

import csv
import hashlib
import json
import shutil
import time
from pathlib import Path

import cv2
import numpy as np

from opencv_crop_proposals import DUPLICATE_IOU, iou, propose_boxes
from opencv_pilot_render import create_render_invoker, render_sheet, write_json

REPO = Path(__file__).resolve().parents[2]
V2 = REPO / "version-2"
SPLIT_PATH = V2 / "data/phase-2/split.json"
QUEUE_PATH = V2 / "data/processed/phase-3/full-review/queue.csv"
APPROVED_ROOT = V2 / "data/processed/phase-3/full-review"
RENDERER = V2 / "src/render-crop-sheet.ps1"
OUTPUT = V2 / "data/processed/phase-3/opencv-proposal-pilot"

SELECTION = (
    "assets/species/Seagrass/Cymodocea rotundata dataset/inaturalist/106786440_1_inat.jpg",
    "assets/species/Seagrass/Cymodocea rotundata dataset/inaturalist/217048997_1_inat.jpg",
    "assets/species/Seagrass/Cymodocea serrulata dataset (all)/inaturalist/203595292_1_inat.jpeg",
    "assets/species/Seagrass/Syringodium isoetifolium dataset (all)/inaturalist/305212042_1_inat.jpg",
    "assets/species/Seagrass/Halodule pinifolia dataset (all)/inaturalist/28784598_1_inat.jpg",
    "assets/species/Seagrass/Halodule uninervis dataset (all)/inaturalist/194698231_1_inat.jpeg",
    "assets/species/Seagrass/Enhalus acoroides dataset (all)/inaturalist/146280372_1_inat.jpeg",
    "assets/species/Seagrass/Enhalus acoroides dataset (all)/inaturalist/217491250_1_inat.jpeg",
    "assets/species/Seagrass/Thalassia hemprichii dataset (all)/inaturalist/262673716_1_inat.jpeg",
    "assets/species/Seagrass/Thalassia hemprichii dataset (all)/inaturalist/294739913_1_inat.jpg",
    "assets/species/Seagrass/Halophila minor dataset (all)/inaturalist/390248441_2_inat.jpg",
    "assets/species/Seagrass/Halophila minor dataset (all)/inaturalist/98965319_1_inat.jpeg",
)

BLADE_CLASS = {
    "Cymodocea rotundata": "narrow strap",
    "Cymodocea serrulata": "narrow serrated strap",
    "Syringodium isoetifolium": "narrow cylindrical",
    "Halodule pinifolia": "narrow strap",
    "Halodule uninervis": "narrow strap",
    "Enhalus acoroides": "broad strap",
    "Thalassia hemprichii": "broad strap",
    "Halophila minor": "broad oval leaf",
}

OVERLAP_IOU = 0.15


def read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_context():
    split = read_json(SPLIT_PATH)
    train = {row["path"]: row for row in split["photos"] if row["split"] == "train"}
    queue = {
        row["source"]: row
        for row in csv.DictReader(QUEUE_PATH.open(encoding="utf-8-sig", newline=""))
    }
    approved = {}
    for manifest in APPROVED_ROOT.glob("*/*/crops.json"):
        for crop in read_json(manifest):
            if crop.get("decision") != "approved":
                continue
            approved.setdefault(crop["source"], []).append(
                {
                    "number": crop["number"],
                    "bounds": [int(value) for value in crop["bounds"]],
                    "folder": manifest.parent,
                    "file": crop["file"],
                }
            )
    for rows in approved.values():
        rows.sort(key=lambda row: int(row["number"]))
    return train, queue, approved


def background_stats(image: np.ndarray):
    small = cv2.resize(image, (160, 120))
    saturation = float(cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[:, :, 1].mean())
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    return round(saturation, 1), round(float(cv2.Canny(gray, 50, 150).mean()), 1)


def export_proposals(image: np.ndarray, photo_id: str, proposals, sheet_dir: Path):
    records = []
    sheet_crops = []
    for index, proposal in enumerate(proposals, start=1):
        x, y, w, h = proposal["x"], proposal["y"], proposal["width"], proposal["height"]
        crop_name = f"{photo_id}-proposal{index:02d}.png"
        crop_path = OUTPUT / "crops" / crop_name
        if not cv2.imwrite(str(crop_path), image[y : y + h, x : x + w]):
            raise RuntimeError(f"cannot write crop {crop_path}")
        pixels = image[y : y + h, x : x + w]
        saved = cv2.imread(str(crop_path))
        if saved is None or saved.shape[:2] != (h, w) or not np.array_equal(saved, pixels):
            raise ValueError(f"crop pixel mismatch {crop_name}")
        records.append(
            {
                "id": photo_id,
                "source": proposal["source"],
                "species": proposal["species"],
                "observation_group": proposal["observation_group"],
                "observation_id": proposal["observation_id"],
                "x": x,
                "y": y,
                "width": w,
                "height": h,
                "proposal_method": proposal["method"],
                "score": proposal["score"],
                "crop_file": f"crops/{crop_name}",
            }
        )
        sheet_crops.append({"file": crop_name, "number": index, "bounds": [x, y, w, h]})
        shutil.copy2(crop_path, sheet_dir / crop_name)
    return records, sheet_crops


def export_approved(approved_rows, sheet_dir: Path, proposals):
    sheet_crops = []
    overlaps = []
    for index, row in enumerate(approved_rows, start=1):
        name = f"approved-{index:02d}.png"
        shutil.copy2(row["folder"] / row["file"], sheet_dir / name)
        sheet_crops.append({"file": name, "number": f"A{index}", "bounds": row["bounds"]})
        best = max(
            (iou(row["bounds"], (p["x"], p["y"], p["width"], p["height"])) for p in proposals),
            default=0.0,
        )
        overlaps.append(
            {
                "id": row["id"],
                "approved_number": row["number"],
                "bounds": row["bounds"],
                "best_iou": round(best, 4),
                "overlapping_proposal": best >= OVERLAP_IOU,
            }
        )
    return sheet_crops, overlaps


def main() -> None:
    if OUTPUT.exists():
        raise SystemExit(f"Pilot output already exists; refusing to overwrite: {OUTPUT}")
    started = time.perf_counter()
    train, queue, approved = load_context()
    for source in SELECTION:
        if source not in train:
            raise ValueError(f"source not assigned to training: {source}")
        if source not in queue:
            raise ValueError(f"source missing from Phase 3 queue: {source}")
        if source not in approved:
            raise ValueError(f"source has no approved crops: {source}")

    for folder in ("originals", "crops", "sheets"):
        (OUTPUT / folder).mkdir(parents=True, exist_ok=True)
    render_script = OUTPUT / "invoke-existing-renderer.ps1"
    create_render_invoker(render_script, RENDERER)

    selection_records = []
    proposal_records = []
    per_photo = {}
    overlap_results = []
    verified = {"split_train": 0, "sha256_match": 0, "queue_match": 0, "boxes_inside_image": 0}

    for source in SELECTION:
        photo_started = time.perf_counter()
        split_row, queue_row = train[source], queue[source]
        if sha256(REPO / source) != split_row["sha256"]:
            raise ValueError(f"source sha256 mismatch: {source}")
        if queue_row["sha256"] != split_row["sha256"] or queue_row["species"] != split_row["species"]:
            raise ValueError(f"queue/split mismatch: {source}")
        verified["split_train"] += 1
        verified["sha256_match"] += 1
        verified["queue_match"] += 1

        photo_id = queue_row["id"]
        image = cv2.imread(str(REPO / source), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"cannot decode source: {source}")
        image_h, image_w = image.shape[:2]
        proposals = propose_boxes(image)
        for proposal in proposals:
            if (
                proposal["x"] < 0
                or proposal["y"] < 0
                or proposal["x"] + proposal["width"] > image_w
                or proposal["y"] + proposal["height"] > image_h
            ):
                raise ValueError(f"invalid proposal bounds: {source}")
            verified["boxes_inside_image"] += 1
            proposal.update(
                {
                    "source": source,
                    "species": split_row["species"],
                    "observation_group": split_row["group"],
                    "observation_id": split_row.get("observation_id", ""),
                }
            )

        approved_rows = []
        for row in approved[source]:
            approved_rows.append(
                {
                    "id": photo_id,
                    "number": row["number"],
                    "bounds": row["bounds"],
                    "folder": row["folder"],
                    "file": row["file"],
                }
            )
        sheet_dir = OUTPUT / "sheets" / photo_id
        sheet_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / source, OUTPUT / "originals" / f"{photo_id}-original{Path(source).suffix}")

        crop_records, sheet_crops = export_proposals(image, photo_id, proposals, sheet_dir)
        proposal_records.extend(crop_records)
        approved_sheet_crops, overlaps = export_approved(approved_rows, sheet_dir, proposals)
        sheet_crops.extend(approved_sheet_crops)
        overlap_results.extend(overlaps)
        sheet = render_sheet(render_script, REPO, queue_row, sheet_dir, sheet_crops)
        saturation, edge = background_stats(image)
        selection_records.append(
            {
                "id": photo_id,
                "batch": queue_row["batch"],
                "source": source,
                "species": split_row["species"],
                "observation_group": split_row["group"],
                "sha256": split_row["sha256"],
                "image_size": [image_w, image_h],
                "approved_crop_count": len(approved_rows),
                "blade_class": BLADE_CLASS[split_row["species"]],
                "background_mean_saturation": saturation,
                "background_edge_mean": edge,
                "review_sheet": str(sheet.relative_to(V2)).replace("\\", "/"),
            }
        )
        per_photo[photo_id] = {
            "proposals": len(proposals),
            "approved_boxes": len(approved_rows),
            "seconds": round(time.perf_counter() - photo_started, 3),
        }

    write_json(OUTPUT / "selection.json", selection_records)
    write_json(OUTPUT / "proposals.json", proposal_records)
    with (OUTPUT / "proposals.csv").open("w", encoding="utf-8", newline="") as stream:
        fields = [
            "id",
            "source",
            "species",
            "observation_group",
            "observation_id",
            "x",
            "y",
            "width",
            "height",
            "proposal_method",
            "score",
            "crop_file",
        ]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(proposal_records)
    write_json(OUTPUT / "approved-overlap.json", overlap_results)
    report = {
        "photos_processed": len(per_photo),
        "total_proposals": len(proposal_records),
        "proposals_per_photo": per_photo,
        "runtime_seconds": round(time.perf_counter() - started, 3),
        "overlap_threshold_iou": OVERLAP_IOU,
        "duplicate_suppression_iou": DUPLICATE_IOU,
        "approved_boxes_compared": len(overlap_results),
        "approved_boxes_with_overlapping_proposal": sum(
            1 for row in overlap_results if row["overlapping_proposal"]
        ),
        "verification": verified,
        "outputs": {
            "selection": "selection.json",
            "proposals_json": "proposals.json",
            "proposals_csv": "proposals.csv",
            "overlap": "approved-overlap.json",
            "crops": "crops/",
            "originals": "originals/",
            "review_sheets": "sheets/<photo-id>/<photo-id>-review.jpg",
        },
    }
    write_json(OUTPUT / "report.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

"""Hash the safe worklist and emit cross-observation dHash review pairs and sheets."""
import argparse
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from ml.src.preprocess import qc_path


def dhash(image):
    pixels = list(image.convert("L").resize((9, 8), Image.Resampling.LANCZOS).get_flattened_data())
    value = 0
    for y in range(8):
        for x in range(8):
            offset = y * 9 + x
            value = (value << 1) | (pixels[offset + 1] > pixels[offset])
    return value


def audit(worklist):
    photos, hashes = {}, []
    for item in worklist:
        path = item["path"]
        raw = Path(path).read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if item["expected_sha256"] and digest != item["expected_sha256"]:
            raise ValueError(f"Image changed: {path}")
        entry = photos[path] = {"sha256": digest}
        try:
            with Image.open(io.BytesIO(raw)) as opened:
                image = ImageOps.exif_transpose(opened)
                entry["size"] = image.size
                value = dhash(image)
        except (OSError, ValueError):
            entry["qc"] = "unreadable"
            continue
        if item["new_candidate"]:
            entry["qc"] = qc_path(Path(path)) or "passed"
        hashes.append((item["observation_id"], path, value))
    pairs = []
    for index, (oid, path, value) in enumerate(hashes):
        for other_oid, other_path, other_value in hashes[index + 1:]:
            if oid == other_oid:
                continue
            distance = (value ^ other_value).bit_count()
            if distance <= 8:
                pairs.append({"paths": [path, other_path], "distance": distance,
                              "exact": photos[path]["sha256"] == photos[other_path]["sha256"]})
    return {"photos": photos, "cross_observation_dhash8": pairs,
            "dhash_method": "EXIF-oriented original rendition, grayscale Lanczos 9x8"}


def sheet(entries, out):
    width, height = 260, 196
    columns = 4
    board = Image.new("RGB", (width * columns, height * ((len(entries) + columns - 1) // columns)), "white")
    draw = ImageDraw.Draw(board)
    for index, (path, caption) in enumerate(entries):
        x, y = (index % columns) * width, (index // columns) * height
        with Image.open(path) as opened:
            image = ImageOps.exif_transpose(opened).convert("RGB")
            image.thumbnail((width - 8, height - 26))
            board.paste(image, (x + (width - image.width) // 2, y))
        draw.text((x + 4, y + height - 24), caption, fill="black")
    board.save(out, quality=88)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worklist", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("sheets", type=Path)
    args = parser.parse_args()
    worklist = json.loads(args.worklist.read_bytes())
    report = audit(worklist)
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, sort_keys=True, indent=2)
    args.sheets.mkdir(exist_ok=True)
    minor = defaultdict(list)
    for row in worklist:
        if row["label"] != "halophila_minor":
            continue
        path = row["path"]
        if report["photos"][path].get("qc") == "unreadable":
            continue
        minor[row["new_candidate"]].append((path, f'{row["observation_id"]} / {row["photo_id"]}'))
    for new, entries in minor.items():
        sheet(entries, args.sheets / ("minor-new.jpg" if new else "minor-local.jpg"))
    pairs = report["cross_observation_dhash8"]
    for start in range(0, len(pairs), 24):
        entries = []
        for index, pair in enumerate(pairs[start:start + 24], start + 1):
            for side, path in zip("AB", pair["paths"]):
                entries.append((path, f"{index}{side}  d={pair['distance']}  {Path(path).stem[:18]}"))
        sheet(entries, args.sheets / f"pair-review-{start + 1:03}.jpg")
    print(f"{len(report['photos'])} safe reads, {len(pairs)} cross-observation candidates")


if __name__ == "__main__":
    main()

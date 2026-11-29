import csv
import html
import urllib.parse
from pathlib import Path

from audit_common import AUDIT, ROOT, ensure_dirs, load_manifest, read_json, write_json

ROOT_PREFIX = "../../../../"


def escaped(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def image_src(relative):
    return ROOT_PREFIX + urllib.parse.quote(relative.replace("\\", "/"))


def load_inputs():
    labels = read_json(AUDIT / "labels" / "source-label-flags.json")["flags"]
    normalizations = read_json(AUDIT / "labels" / "source-name-normalizations.json")
    model = read_json(AUDIT / "labels" / "model-label-flags.json")["flags"]
    comparison = read_json(AUDIT / "images" / "validation-flag-comparison.json")
    paired = read_json(AUDIT / "images" / "paired-views.json")
    with (AUDIT / "images" / "crop-metrics.csv").open("r", encoding="utf-8", newline="") as stream:
        crops = list(csv.DictReader(stream))
    priority = read_json(ROOT / "version-2/data/processed/phase-4/preprocessing-audit/audit-results.json")[
        "photo_audit"]["priority_label_and_visibility_review"]
    return {
        "source": {row["path"]: row for row in labels},
        "normalizations": {row["path"]: row for row in normalizations},
        "model": {row["path"]: row for row in model},
        "validation": {row["path"]: row for row in comparison["photos"]},
        "paired": paired,
        "crops": crops,
        "priority": priority,
        "manifest": {row["path"]: row for row in load_manifest()},
    }


def make_case(path, category, reasons, image=None, image_kind="original", extra=None):
    inputs = CURRENT
    source = inputs["source"].get(path, {})
    validation = inputs["validation"].get(path, {})
    model = inputs["model"].get(path, {})
    manifest = inputs["manifest"].get(path, {})
    normalization = inputs["normalizations"].get(path, {})
    prediction = validation.get("model_prediction") or model.get("oof_prediction") or ""
    prediction_kind = "validation" if validation else "OOF training" if model else ""
    observation_id = source.get("observation_id") or str(manifest.get("observation_id") or "")
    return {
        "category": category,
        "image": image or path,
        "image_kind": image_kind,
        "source_path": path,
        "working_label": source.get("working_label") or validation.get("species") or "",
        "observation_id": observation_id,
        "photo_id": source.get("photo_id") or str(manifest.get("photo_id") or ""),
        "source_taxon_name": source.get("source_taxon_name") or normalization.get("raw_source_taxon_name") or "",
        "normalized_source_taxon_name": source.get("normalized_source_taxon_name")
                                        or normalization.get("normalized_source_taxon_name") or "",
        "taxonomy_reference": normalization.get("taxonomy_reference") or "",
        "source_identification": source.get("source_identification")
                                 or normalization.get("source_identification") or "",
        "source_status": source.get("source_status") or "",
        "model_prediction": prediction,
        "prediction_kind": prediction_kind,
        "reasons": reasons,
        "extra": extra or "",
        "observation_url": f"https://www.inaturalist.org/observations/{observation_id}" if observation_id else "",
        "photo_url": manifest.get("photo_url") or "",
    }


def build_cases(inputs):
    global CURRENT
    CURRENT = inputs
    cases = []
    seen = set()

    def add(path, category, reasons, image=None, image_kind="original", extra=""):
        if path in seen:
            return
        seen.add(path)
        cases.append(make_case(path, category, reasons, image, image_kind, extra))

    for path, row in inputs["source"].items():
        if row["source_label_disagreement"] is True or row["source_label_disagreement"] == "True":
            reasons = [flag for flag in row["flags"].split(";") if flag] or ["source label conflict"]
            if row.get("source_name_normalized"):
                reasons.append(f"source name normalized: {row['source_taxon_name']} -> "
                               f"{row['normalized_source_taxon_name']}")
            add(path, "Source-label conflict", reasons)

    for row in inputs["priority"]:
        path = row["path"]
        source = inputs["source"].get(path, {})
        reasons = ["priority missed rare species", f"grid 17 predicted {row['prediction']}"]
        if source.get("source_label_disagreement") == "True":
            reasons.append(f"source label: {source.get('source_taxon_name', '')} "
                           f"(normalized: {source.get('normalized_source_taxon_name', '')})")
        elif path in inputs["normalizations"]:
            item = inputs["normalizations"][path]
            reasons.append(f"source name normalized: {item['raw_source_taxon_name']} -> "
                           f"{item['normalized_source_taxon_name']}")
        add(path, "Priority 12 missed rare photos", reasons)

    paired_paths = []
    for group in inputs["paired"]:
        for photo in group["photos"]:
            paired_paths.append((photo["path"], group))
    for path, group in paired_paths:
        validation = inputs["validation"].get(path, {})
        reasons = [f"paired observation {group['group']}",
                   "correct" if validation.get("correct") else "incorrect",
                   *validation.get("flags", [])]
        add(path, "Paired framing example", reasons,
            extra=f"prediction changed in observation: {group['prediction_changed']}")

    for path, row in inputs["model"].items():
        add(path, "Cleanlab OOF label review",
            [f"OOF prediction {row['oof_prediction']}",
             f"margin {row['oof_margin']}",
             "model flag kept separate from source-label disagreement"])

    for path, row in inputs["validation"].items():
        if row["flags"] and path not in seen:
            add(path, "Original image quality flag", list(row["flags"]),
                extra=f"grid 17 correct: {row['correct']}")

    for path, row in inputs["source"].items():
        other = [flag for flag in row["flags"].split(";")
                 if flag and flag != "source_label_disagreement"]
        if other:
            add(path, "Other source record flag", other)

    crop_reasons = {"crop_off_proposal", "background_heavy_crop", "low_plant_coverage_crop",
                    "very_small_crop", "near_full_frame_crop"}
    ranked_crops = sorted(
        (crop for crop in inputs["crops"] if crop_reasons.intersection(crop["flags"].split(";"))),
        key=lambda crop: (float(crop["proposal_iou"]), float(crop["crop_plant_fraction"])))[:30]
    for crop in ranked_crops:
        crop_image = "version-2/data/" + crop["manifest"] + "/" + crop["file"]
        add(crop["source"], "Crop coverage example",
            [flag for flag in crop["flags"].split(";") if flag],
            image=crop_image, image_kind="approved crop",
            extra=f"crop bounds {crop['bounds']}; proposal IoU {float(crop['proposal_iou']):.3f}")

    write_json(AUDIT / "gallery" / "gallery-cases.json", cases)
    return cases


def render(cases):
    counts = {
        "label_records": len(CURRENT["source"]) + sum(
            1 for row in CURRENT["model"].values() if row["path"] not in CURRENT["source"]),
        "original_photos": len(read_json(AUDIT / "images" / "original-metrics-raw.json")),
        "crops": len(CURRENT["crops"]),
        "validation_photos": len(CURRENT["validation"]),
        "gallery_cases": len(cases),
    }
    header = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MarineSee Version 2 audit gallery</title><style>
body{{font-family:system-ui,sans-serif;margin:0;background:#f4f6f8;color:#17212b}}
header{{padding:18px 24px;background:#123b4a;color:white}}main{{padding:18px 24px}}
.stats{{display:flex;gap:18px;flex-wrap:wrap}}.card{{background:white;border-radius:8px;padding:16px;margin:14px 0;box-shadow:0 1px 3px #0002;display:grid;grid-template-columns:240px 1fr;gap:16px}}
img{{max-width:230px;max-height:230px;object-fit:contain;background:#ddd}}h2{{font-size:16px;margin:0 0 8px}}
table{{border-collapse:collapse;width:100%}}td{{padding:3px 8px;border-bottom:1px solid #eee;vertical-align:top}}
td:first-child{{width:150px;color:#456}}.badge{{display:inline-block;background:#e8f1f5;border-radius:12px;padding:2px 7px;margin:2px;font-size:12px}}
.warn{{background:#fff2d9}}.conflict{{background:#ffe4e4}}.paired{{background:#e9f7e9}}.model{{background:#eee8ff}}
a{{color:#126}}small{{color:#667}}
</style></head><body><header><h1>MarineSee Version 2 audit gallery</h1>
<div class="stats"><span>{counts['original_photos']} originals checked</span>
<span>{counts['crops']} approved crops checked</span>
<span>{counts['validation_photos']} validation predictions checked</span>
<span>{counts['gallery_cases']} review cases shown</span></div>
<p>Working labels and the split were not changed. Model flags are kept separate from source-label flags.</p>
</header><main>"""
    sections = {}
    for case in cases:
        sections.setdefault(case["category"], []).append(case)
    body = []
    for category, items in sections.items():
        css = "conflict" if "conflict" in category.lower() else "paired" if "paired" in category.lower() else "model" if "OOF" in category else "warn" if "quality" in category or "coverage" in category else ""
        body.append(f"<h2>{escaped(category)} ({len(items)})</h2>")
        for case in items:
            badges = "".join(f'<span class="badge">{escaped(reason)}</span>' for reason in case["reasons"])
            links = []
            if case["observation_url"]:
                links.append(f'<a href="{escaped(case["observation_url"])}">observation</a>')
            if case["photo_url"]:
                links.append(f'<a href="{escaped(case["photo_url"])}">source photo</a>')
            body.append(f"""<div class="card {css}"><img src="{escaped(image_src(case['image']))}" alt="{escaped(case['source_path'])}">
<div><h2>{escaped(case['working_label'])} — {escaped(case['image_kind'])}</h2>
<table>
<tr><td>Working label</td><td>{escaped(case['working_label'])}</td></tr>
<tr><td>Source ID</td><td>observation {escaped(case['observation_id'])}, photo {escaped(case['photo_id'])} {''.join(links)}</td></tr>
<tr><td>Source taxon (raw)</td><td>{escaped(case['source_taxon_name'])}</td></tr>
<tr><td>Source taxon (normalized)</td><td>{escaped(case['normalized_source_taxon_name'])}</td></tr>
<tr><td>Taxonomy reference</td><td><small>{escaped(case['taxonomy_reference'])}</small></td></tr>
<tr><td>Source identification</td><td>{escaped(case['source_identification'])} ({escaped(case['source_status'])})</td></tr>
<tr><td>Model prediction</td><td>{escaped(case['model_prediction'])} {escaped(case['prediction_kind'])}</td></tr>
<tr><td>Why flagged</td><td>{badges}</td></tr>
<tr><td>Extra</td><td><small>{escaped(case['extra'])}</small></td></tr>
<tr><td>Local path</td><td><small>{escaped(case['source_path'])}</small></td></tr>
</table></div></div>""")
    output = AUDIT / "gallery" / "index.html"
    output.write_text(header + "".join(body) + "</main></body></html>", encoding="utf-8")
    return output


def run():
    ensure_dirs()
    inputs = load_inputs()
    cases = build_cases(inputs)
    output = render(cases)
    print(f"Wrote {output} with {len(cases)} cases")
    return output


if __name__ == "__main__":
    run()

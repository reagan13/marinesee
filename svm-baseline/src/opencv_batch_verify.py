from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import cv2

REPO = Path(__file__).resolve().parents[2]
V2 = REPO / "version-2"
BATCH_ROOT = V2 / "data/processed/phase-3/opencv-batch"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    summary = read_json(BATCH_ROOT / "eligibility-summary.json")
    split = read_json(V2 / "data/phase-2/split.json")
    split_rows = {row["path"]: row for row in split["photos"]}
    holds = {row["path"] for row in read_json(V2 / "data/phase-3/training-holds.json")}
    findings = []
    per_species = {}
    all_sources = set()

    for species, info in summary["per_species"].items():
        slug = info["slug"]
        output = BATCH_ROOT / slug
        worklist = {row["source"]: row for row in read_rows(BATCH_ROOT / "species-worklists" / f"{slug}.csv")}
        results = read_rows(output / "results.csv")
        proposals = read_rows(output / "proposals.csv")
        result_sources = {row["source"] for row in results}
        issues = []

        if set(worklist) != result_sources:
            issues.append(
                {
                    "issue": "result_source_mismatch",
                    "missing": sorted(set(worklist) - result_sources),
                    "extra": sorted(result_sources - set(worklist)),
                }
            )
        if len(results) != len(result_sources):
            issues.append({"issue": "duplicate_result_rows"})

        for row in results:
            source = row["source"]
            expected = worklist.get(source)
            if not expected:
                continue
            split_row = split_rows.get(source)
            if not split_row or split_row["split"] != "train" or source in holds:
                issues.append({"issue": "ineligible_source_in_results", "source": source})
            if split_row and (split_row["species"] != species or split_row["group"] != expected["observation_group"]):
                issues.append({"issue": "provenance_mismatch", "source": source})
            source_path = REPO / source
            if not source_path.is_file():
                issues.append({"issue": "missing_original", "source": source})
            elif sha256(source_path) != expected["sha256"]:
                issues.append({"issue": "source_sha256_mismatch", "source": source})
            sheet = output / f"{row['id']}-review.jpg"
            if row["outcome"] == "proposed" and not sheet.is_file():
                issues.append({"issue": "missing_review_sheet", "source": source, "path": str(sheet)})
            if row["outcome"] != "proposed" and sheet.exists():
                issues.append({"issue": "sheet_for_non_proposed_source", "source": source})

        keys = Counter((row["source"], row["x"], row["y"], row["width"], row["height"]) for row in proposals)
        duplicates = [key for key, count in keys.items() if count > 1]
        if duplicates:
            issues.append({"issue": "duplicate_proposal_geometry", "examples": duplicates[:5]})

        proposal_sources = {row["source"] for row in proposals}
        for row in proposals:
            source = row["source"]
            expected = worklist.get(source)
            if not expected:
                issues.append({"issue": "proposal_source_not_in_worklist", "source": source})
                continue
            if row["species"] != species or row["observation_group"] != expected["observation_group"]:
                issues.append({"issue": "proposal_provenance_mismatch", "source": source})
            if row["status"] != "proposed":
                issues.append({"issue": "proposal_wrong_status", "source": source, "status": row["status"]})
            try:
                x, y, w, h = (int(row[key]) for key in ("x", "y", "width", "height"))
            except (TypeError, ValueError):
                issues.append({"issue": "non_integer_bounds", "source": source})
                continue
            image = cv2.imread(str(REPO / source), cv2.IMREAD_COLOR)
            if image is None:
                issues.append({"issue": "unreadable_source_during_verify", "source": source})
                continue
            image_h, image_w = image.shape[:2]
            if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > image_w or y + h > image_h:
                issues.append({"issue": "out_of_bounds_proposal", "source": source, "bounds": [x, y, w, h]})
            crop = output / row["crop_file"]
            if not crop.is_file():
                issues.append({"issue": "missing_crop_file", "source": source, "path": str(crop)})
            if row["sheet_file"] != f"{row['id']}-review.jpg":
                issues.append({"issue": "sheet_name_mismatch", "source": source})

        outcomes = Counter(row["outcome"] for row in results)
        if set(proposal_sources) != {row["source"] for row in results if row["outcome"] == "proposed"}:
            issues.append({"issue": "proposal_result_mismatch"})
        overlap = all_sources & set(worklist)
        if overlap:
            issues.append({"issue": "source_in_multiple_species", "sources": sorted(overlap)[:5]})
        all_sources.update(worklist)

        per_species[species] = {
            "slug": slug,
            "eligible": len(worklist),
            "result_rows": len(results),
            "outcomes": dict(outcomes),
            "proposal_rows": len(proposals),
            "review_sheets": sum(1 for row in results if row["outcome"] == "proposed" and (output / f"{row['id']}-review.jpg").is_file()),
            "issues": issues,
        }
        findings.extend({"species": species, **issue} for issue in issues)

    report = {
        "eligible_count": summary["eligible_count"],
        "verified_source_count": len(all_sources),
        "total_result_rows": sum(item["result_rows"] for item in per_species.values()),
        "total_proposal_rows": sum(item["proposal_rows"] for item in per_species.values()),
        "total_review_sheets": sum(item["review_sheets"] for item in per_species.values()),
        "conflicts_from_worklist_build": summary["conflicts"],
        "worklist_build_skipped": summary["skipped"],
        "findings": findings,
        "per_species": per_species,
        "passed": not findings and len(all_sources) == summary["eligible_count"],
    }
    path = BATCH_ROOT / "verification-report.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("eligible_count", "verified_source_count", "total_result_rows", "total_proposal_rows", "total_review_sheets", "passed")}, indent=2))
    for species, item in per_species.items():
        print(species, item["eligible"], item["outcomes"], item["proposal_rows"], item["review_sheets"], "issues:", len(item["issues"]))


if __name__ == "__main__":
    main()

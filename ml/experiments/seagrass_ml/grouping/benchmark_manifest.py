"""Consolidate the nine-species evidence snapshot. Emits a non-training manifest."""
import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

from ml.src.dataset_contract import STUDY_SPECIES
from .nine_species import LICENSES, canonical_hash

ORIGINAL = "assets/species/Seagrass/"
THALASSIA = ORIGINAL + "Thalassia hemprichii dataset (all)/inaturalist/"
SYNONYMS = {"Oceana serrulata": "cymodocea_serrulata"}
VERSIONS = {"cc0": "publicdomain/zero/1.0", "cc-by": "licenses/by/4.0",
            "cc-by-nc": "licenses/by-nc/4.0"}
UNRESOLVED_PROTECTED = {"330846955", "19727455"}
SESSIONS = [
    ("414938885", "414938892", "414938909", "414938914", "414938915"),
    ("399637455", "399637459"),
]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def index(rows, key):
    found = {}
    for row in rows:
        value = key(row)
        if value in found:
            raise ValueError(f"Repeated audit key: {value}")
        found[value] = row
    return found


def photo(label, oid, pid, path, taxon, grade, license_code, credit, found, qc,
          digest=None, split=None, visual="", gate=()):
    reasons = list(gate)
    if not found:
        reasons.append("exact_source_photo_unverified")
    if SYNONYMS.get(taxon, taxon.lower().replace(" ", "_")) != label:
        reasons.append("source_taxon_mismatch_or_unverified")
    if license_code not in LICENSES or not credit:
        reasons.append("per_photo_license_or_credit_unverified_or_ineligible")
    if qc != "passed":
        reasons.append("qc_" + qc)
    if visual:
        reasons.append("visual_flag")
    return {
        "label": label, "observation_id": oid, "photo_id": pid, "path": path,
        "source_observation": "https://www.inaturalist.org/observations/" + oid,
        "source_photo": "https://www.inaturalist.org/photos/" + pid if pid else None,
        "source_taxon": taxon, "community_grade": grade, "exact_source_photo_found": found,
        "license": license_code, "credit": credit,
        "license_reference": ("https://creativecommons.org/" + VERSIONS[license_code] + "/")
        if license_code in VERSIONS else None,
        "license_reference_basis": "Creative Commons reference for the iNaturalist license code",
        "modifications": "Source download rendition. Audit thumbnails kept separately.",
        "qc": qc, "image_sha256": digest, "historical_phase_one_split": split,
        "visual_evidence": visual or None, "expert_photo_label": None,
        "screen_reasons": reasons,
    }


def build(draft, original, thal, review, minor, sessions, image_audit, visual):
    observations = draft["observations"]
    old = index(original, lambda item: item["path"])
    reviews = index(review, lambda item: item["photo_id"])
    visual_notes = index(visual["photos"], lambda item: item["path"])
    rows = []
    draft_thalassia = {
        item["rel_path"]: item["image_sha256"]
        for group in observations for item in group["photos"] if "image_sha256" in item
    }
    for group in observations:
        for item in group["photos"]:
            if "historical_decision" not in item:
                continue
            path = item["rel_path"]
            oid, label = group["observation_id"], group["label"]
            src = old.pop(path, {})
            pid = re.search(r"/photos/(\d+)/", item["metadata"]["url"] or "")
            pid = pid[1] if pid else src.get("photo_id", "")
            if src and (src["observation"], src["photo_id"], src["label"], src["source"]) != (
                oid, pid, label, "https://www.inaturalist.org/photos/" + pid
            ):
                raise ValueError(f"Source audit disagrees with ledger: {path}")
            if bool(src) != item["draft_eligible"]:
                raise ValueError(f"Original audit coverage disagrees with ledger: {path}")
            row = photo(label, oid, pid, ORIGINAL + path, src.get("taxon", ""),
                        src.get("grade", ""), src.get("license", ""), src.get("credit", ""),
                        src.get("photo_found") == "True", "passed" if item["draft_eligible"]
                        else item["historical_decision"], item["recorded_image_sha256"],
                        item["historical_split"])
            row["historical_qc_reason"] = item["historical_qc_reason"]
            row["historical_habitat_waived"] = item["historical_habitat_waived"]
            rows.append(row)
    if old:
        raise ValueError(f"Unjoined original source rows: {len(old)}")

    for src in thal:
        if src["variant"] != "all":
            continue
        oid, pid = src["observation_id"], src["photo_id"]
        path = THALASSIA + src["filename"]
        rv = reviews.pop(pid, {})
        if rv and (rv["local_path"], rv["observation_id"], rv["photo_license"], rv["attribution"]) != (
            path, oid, src["photo_license"], src["attribution"]
        ):
            raise ValueError(f"Review disagrees with source audit: {path}")
        gate = []
        if src["quality_grade"] != "research":
            gate.append("outside_recorded_thalassia_qc_population")
        if src["duplicate_conflict"] == "True":
            gate.append("recorded_thalassia_historical_exact_conflict")
        rows.append(photo("thalassia_hemprichii", oid, pid, path, src["taxon"],
                          src["quality_grade"], src["photo_license"], src["attribution"],
                          src["photo_found"] == "True", rv.get("qc_result", "pending"),
                          digest=draft_thalassia.get(path),
                          visual=rv.get("review_notes", ""), gate=gate))
    if reviews:
        raise ValueError(f"Unjoined Thalassia review rows: {len(reviews)}")

    audited = image_audit.get("photos", {})
    for src in minor:
        oid, pid = src["observation_id"], src["photo_id"]
        obs = sessions[oid]
        if obs["taxon"] != "Halophila minor" or pid not in obs["photo_ids"]:
            raise ValueError(f"New source evidence disagrees for {oid}/{pid}")
        path = f"data/raw/nine-species-minor/{pid}.jpg"
        row = photo("halophila_minor", oid, pid, path, obs["taxon"], src["grade"],
                    src["license"], src["attribution"], True,
                    audited.get(path, {}).get("qc", "pending"))
        row["capture_evidence"] = {k: obs[k] for k in ("observer_id", "observed_at", "public_place")}
        rows.append(row)
    index(rows, lambda row: row["path"])

    label_reviews = index(visual.get("label_reviews", []), lambda item: item["path"])
    parent = {row["observation_id"]: row["observation_id"] for row in rows}

    def component(key):
        while key != parent[key]:
            key = parent[key]
        return key

    def link(ids):
        roots = sorted({component(key) for key in ids})
        for other in roots[1:]:
            parent[other] = roots[0]

    protected = {row["observation_id"] for row in rows if row["historical_phase_one_split"] == "test"}
    if (len(protected), sum(row["historical_phase_one_split"] == "test" for row in rows)) != (229, 245):
        raise ValueError("Frozen test membership drift")
    blocked_reads = protected | UNRESOLVED_PROTECTED
    exact = defaultdict(list)
    photo_ids = defaultdict(list)
    for row in rows:
        entry = audited.get(row["path"])
        if entry:
            if entry.get("qc") == "unreadable" and "qc_unreadable" not in row["screen_reasons"]:
                row["screen_reasons"].append("qc_unreadable")
            if row["observation_id"] in blocked_reads or "recorded_thalassia_historical_exact_conflict" in row["screen_reasons"]:
                raise ValueError(f"Protected audit read: {row['path']}")
            if row["image_sha256"] and row["image_sha256"] != entry["sha256"]:
                raise ValueError(f"Image changed: {row['path']}")
            row["image_sha256"] = entry["sha256"]
        if row["image_sha256"]:
            exact[row["image_sha256"]].append(row)
        if row["photo_id"]:
            photo_ids[row["photo_id"]].append(row)
        if row["path"] in visual_notes:
            note = visual_notes.pop(row["path"])
            row["visual_evidence"] = note["evidence"]
            if note["hold"]:
                row["screen_reasons"].append("visual_flag")
    if visual_notes:
        raise ValueError("Unjoined visual evidence")

    for grouped in (exact, photo_ids):
        for members in grouped.values():
            if len(members) < 2:
                continue
            link([row["observation_id"] for row in members])
            if len({row["label"] for row in members}) > 1:
                for row in members:
                    row["screen_reasons"].append("cross_label_exact_or_source_photo_conflict")
    for session in visual.get("manual_session_evidence", []):
        link(session["observation_ids"])
    if not visual.get("manual_session_evidence"):
        for ids in SESSIONS:
            link(ids)
    for edge in visual["confirmed_links"]:
        link(edge["observation_ids"])
        if edge["kind"] == "cross_label_same_capture":
            for row in rows:
                if row["observation_id"] in edge["observation_ids"]:
                    row["screen_reasons"].append("cross_label_same_capture_review_hold")

    if image_audit and {tuple(pair["paths"]) for pair in image_audit["cross_observation_dhash8"]} != {
            tuple(pair["paths"]) for pair in visual["perceptual_pairs"]}:
        raise ValueError("Perceptual review coverage disagrees with image audit")
    protected_groups = {component(key) for key in blocked_reads}
    exposure = defaultdict(set)
    for row in rows:
        if row["historical_phase_one_split"]:
            exposure[component(row["observation_id"])].add(row["historical_phase_one_split"])
    by_label = defaultdict(list)
    for row in sorted(rows, key=lambda item: item["path"]):
        group = component(row["observation_id"])
        row["group_id"] = group
        row["group_phase_one_exposure"] = sorted(exposure[group])
        row["other_historical_exposure"] = "unknown_per_photo"
        if group in protected_groups:
            row["screen_reasons"].append("protected_test_or_unresolved_protected_link")
        if image_audit and row["qc"] == "passed" and not row["screen_reasons"] and row["path"] not in audited:
            raise ValueError(f"Missing hash verification for review candidate: {row['path']}")
        row["disposition"] = "excluded_or_on_hold" if row["screen_reasons"] else "review_candidate"
        review = label_reviews.pop(row["path"], None)
        row["photo_label_review"] = review
        label_reason = "photo_label_pending"
        if review:
            if (review["label"] != row["label"] or review["image_sha256"] != row["image_sha256"]
                    or not review["evidence"] or not review["references"]):
                raise ValueError(f"Label evidence disagrees with image or source: {row['path']}")
            decision = review["decision"]
            if decision not in {"supported_by_photo", "ambiguous_species", "insufficient_photo_detail"}:
                raise ValueError(f"Unknown label review decision: {decision}")
            label_reason = None if decision == "supported_by_photo" else decision
        row["benchmark_reasons"] = sorted(set(row["screen_reasons"] + ([label_reason] if label_reason else [])))
        row["benchmark_eligible"] = not row["benchmark_reasons"] and row["path"] in audited
        by_label[row["label"]].append(row)
    if label_reviews:
        raise ValueError("Unjoined photo label reviews")
    summary = {}
    for label in STUDY_SPECIES:
        items = by_label[label]
        candidates = [row for row in items if row["disposition"] == "review_candidate"]
        cleared = [row for row in items if row["benchmark_eligible"]]
        summary[label] = {
            "manifest_photos": len(items), "review_candidate_photos": len(candidates),
            "review_candidate_observations": len({row["observation_id"] for row in candidates}),
            "review_candidate_groups": len({row["group_id"] for row in candidates}),
            "benchmark_eligible_photos": len(cleared),
            "benchmark_eligible_groups": len({row["group_id"] for row in cleared}),
        }
    return {"verdict": "BLOCKED", "summary": summary,
            "manual_review": visual,
            "historical_near_duplicate_candidates": draft["historical_dhash_candidates"],
            "historical_exact_duplicate_clusters": draft["historical_exact_duplicate_clusters"],
            "photos": sorted(rows, key=lambda row: row["path"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draft", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    draft = json.loads(args.draft.read_bytes())
    declared = draft.pop("ledger_sha256")
    if canonical_hash(draft) != declared:
        raise ValueError("Draft ledger hash mismatch")
    paths = {name: args.evidence / f"marinesee-{name}.csv" for name in (
        "original-source-audit", "thalassia-source-audit", "thalassia-visual-triage",
        "minor-new-candidates")}
    json_paths = {name: args.evidence / f"{name}.json" for name in (
        "minor-sessions", "image-audit", "visual-decisions")}
    manifest = build(draft, *(read_csv(path) for path in paths.values()),
                     *(json.loads(path.read_bytes()) for path in json_paths.values()))
    manifest["input_sha256"] = {name: hashlib.sha256(path.read_bytes()).hexdigest()
                               for name, path in (paths | json_paths).items()}
    manifest["input_sha256"]["draft_canonical"] = declared
    manifest["manifest_sha256"] = canonical_hash(manifest)
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    print(json.dumps(manifest["summary"], indent=2))


if __name__ == "__main__":
    main()

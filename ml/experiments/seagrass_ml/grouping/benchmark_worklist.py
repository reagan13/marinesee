"""Create a protected-safe image worklist and report perceptual candidates."""
import argparse
import json
from pathlib import Path

from .benchmark_manifest import UNRESOLVED_PROTECTED, build, read_csv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draft", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    draft = json.loads(args.draft.read_bytes())
    names = ("original-source-audit", "thalassia-source-audit",
             "thalassia-visual-triage", "minor-new-candidates")
    sources = [read_csv(args.evidence / f"marinesee-{name}.csv") for name in names]
    sessions = json.loads((args.evidence / "minor-sessions.json").read_bytes())
    manifest = build(draft, *sources, sessions, {}, {"photos": [], "confirmed_links": []})
    rows = manifest["photos"]
    protected = {row["observation_id"] for row in rows if row["historical_phase_one_split"] == "test"}
    selected = [
        {"path": row["path"], "observation_id": row["observation_id"], "label": row["label"],
         "photo_id": row["photo_id"], "expected_sha256": row["image_sha256"],
         "new_candidate": row["path"].startswith("data/raw/")}
        for row in rows
        if row["observation_id"] not in protected | UNRESOLVED_PROTECTED
        and "protected_test_or_unresolved_protected_link" not in row["benchmark_reasons"]
        and (row["qc"] == "passed" or row["path"].startswith("data/raw/"))
    ]
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump(selected, handle, indent=2)


if __name__ == "__main__":
    main()

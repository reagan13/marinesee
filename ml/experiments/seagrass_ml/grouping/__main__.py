"""Write a draft selection ledger without opening any dataset image."""

import argparse
import json
from pathlib import Path

from .ledger import load_draft


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    phase_one = Path("ml/artifacts/candidates/phase-01")
    parser.add_argument("--manifest", type=Path, default=phase_one / "split_manifest.json")
    parser.add_argument("--data-root", type=Path, help="Override the manifest's metadata root.")
    parser.add_argument("--dhash-report", type=Path, default=phase_one / "near_duplicate_audit_thr8.json")
    parser.add_argument("--out", type=Path, required=True, help="New JSON file in an existing directory.")
    args = parser.parse_args()
    try:
        ledger = load_draft(args.manifest, args.data_root, args.dhash_report)
        payload = json.dumps(ledger, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        with args.out.open("x", encoding="utf-8", newline="\n") as output:
            output.write(payload)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Ledger build failed: {error}\n")
    print(json.dumps({"ledger_sha256": ledger["ledger_sha256"], **ledger["summary"]}, indent=2))


if __name__ == "__main__":
    main()

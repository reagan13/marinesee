"""Protection evidence for baseline/protected artifacts.

Writes SHA-256 values and a git status/diff transcript for every protected
path. Never modifies the paths it inspects.
"""

from __future__ import annotations

import argparse
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from ml.experiments.seagrass_ml.common.hashing import sha256_file, write_json

SHARED_FILES = (
    "ml/src/dataset_contract.py",
    "ml/src/preprocess.py",
    "ml/src/select_frames.py",
    "ml/src/split.py",
    "ml/src/augment.py",
    "ml/src/features.py",
    "ml/src/train_svm.py",
    "ml/src/tune_svm.py",
    "ml/src/train_curated.py",
    "ml/src/identify.py",
    "ml/src/run_log.py",
    "ml/src/serve_identify.py",
)

PROTECTED_FILES = (
    "ml/artifacts/svm_seagrass_v1.joblib",
    "ml/artifacts/run_log.jsonl",
    "ml/artifacts/run_log.md",
    "ml/artifacts/v1/svm_seagrass_v1.joblib",
    "ml/artifacts/v2/feature_spec.json",
    "ml/artifacts/v2/label_map.json",
    "ml/artifacts/v2/metrics.json",
    "ml/artifacts/v2/svm_seagrass_v2.joblib",
)


def hash_shared(root: Path) -> dict[str, str]:
    """SHA-256 of shared ml/src files before and after a training run."""
    return {
        rel: sha256_file(root / rel) if (root / rel).is_file() else "MISSING"
        for rel in SHARED_FILES
    }


def save_shared_hashes(path: Path, before: dict, after: dict) -> bool:
    lines = ["# Shared-file hash check", "", "| file | before | after | same |", "|---|---|---|---|"]
    same = True
    for key in sorted(before):
        value = after.get(key)
        equal = before[key] == value
        same = same and equal
        lines.append(f"| {key} | {before[key]} | {value} | {equal} |")
    lines += ["", f"unchanged: {same}"]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return same


def protected_paths(root: Path) -> list[str]:
    """Protected files plus every file under ml/artifacts/runs/."""
    paths = list(PROTECTED_FILES)
    runs = root / "ml" / "artifacts" / "runs"
    if runs.is_dir():
        for path in sorted(runs.rglob("*")):
            if path.is_file():
                paths.append(path.relative_to(root).as_posix())
    return paths


def collect_hashes(root: Path) -> dict:
    files = protected_paths(root)
    missing = [rel for rel in files if not (root / rel).is_file()]
    hashes = {rel: sha256_file(root / rel) for rel in files if rel not in missing}
    return {
        "kind": "protected_artifact_hashes",
        "collected_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "root": str(root),
        "file_count": len(hashes),
        "missing": missing,
        "all_present": not missing,
        "files": hashes,
        "note": "SHA-256 over the protected baseline artifacts and run records; no writes to these paths.",
    }


def git_check(root: Path) -> tuple[str, bool]:
    """Return a transcript proving protected paths are unmodified in git."""
    paths = protected_paths(root)
    commands = (
        ["git", "status", "--short", "--", *paths],
        ["git", "diff", "--", *paths],
        ["git", "diff", "--cached", "--", *paths],
    )
    lines = [
        "# Protected-artifact git check",
        "",
        f"checked_at: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        f"root: {root}",
        f"protected_path_count: {len(paths)}",
        "",
    ]
    clean = True
    for cmd in commands:
        out = subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=False)
        body = (out.stdout or "").strip() or "(empty)"
        clean = clean and not (out.stdout or "").strip() and out.returncode == 0
        lines += [f"## {' '.join(cmd[:3])} [+ {len(paths)} paths]", "", "```text", body, "```", ""]
    lines += [f"protected_paths_clean: {clean}", ""]
    return "\n".join(lines), clean


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect protected-artifact evidence.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[4])
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    hashes = collect_hashes(root)
    write_json(out_dir / "protected_artifact_hashes.json", hashes)
    transcript, clean = git_check(root)
    (out_dir / "protected_artifacts_git_check.txt").write_text(transcript, encoding="utf-8")
    print(f"hashed={hashes['file_count']} all_present={hashes['all_present']} git_clean={clean}")


if __name__ == "__main__":
    main()

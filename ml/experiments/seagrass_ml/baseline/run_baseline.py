"""Phase 1 baseline reproduction entry point.

Runs the frozen SVM baseline and writes candidate artifacts only to
ml/artifacts/candidates/phase-01/. Never appends to the global run logs.
Test metrics are produced once under D-010 as evidence, never for selection.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from ml.experiments.seagrass_ml.baseline.context import env_versions, git_info  # noqa: E402
from ml.experiments.seagrass_ml.baseline.protection import (  # noqa: E402
    collect_hashes,
    git_check,
    hash_shared,
    save_shared_hashes,
)
from ml.experiments.seagrass_ml.baseline.record import (  # noqa: E402
    build_counts,
    build_provenance,
    build_run_record,
    build_summary,
)
from ml.experiments.seagrass_ml.baseline.repair_metadata import add_split_fingerprint  # noqa: E402
from ml.experiments.seagrass_ml.baseline.smoke import run_smoke  # noqa: E402
from ml.experiments.seagrass_ml.baseline.training import build_or_load_manifest, run_training  # noqa: E402
from ml.experiments.seagrass_ml.common.hashing import write_json  # noqa: E402
from ml.experiments.seagrass_ml.common.schemas import validate_all  # noqa: E402

DEFAULT_DATA_ROOT = ROOT / "assets" / "species" / "Seagrass"
DEFAULT_OUT = ROOT / "ml" / "artifacts" / "candidates" / "phase-01"


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 1 baseline reproduction (candidate output).")
    parser.add_argument("--root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--skip-manifest-build", action="store_true", help="Use existing manifest in out-dir")
    args = parser.parse_args()

    data_root = args.root.resolve()
    out_dir = args.out_dir.resolve()
    if not data_root.is_dir():
        raise FileNotFoundError(data_root)
    out_dir.mkdir(parents=True, exist_ok=True)

    shared_before = hash_shared(ROOT)
    git = git_info(ROOT)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")

    manifest = build_or_load_manifest(data_root, out_dir, args.skip_manifest_build)
    if "split_fingerprint" not in manifest:
        manifest = add_split_fingerprint(manifest)
        write_json(out_dir / "split_manifest.json", manifest)

    result = run_training(data_root, out_dir, manifest, reuse_manifest=args.skip_manifest_build)
    metrics = result.metrics
    counts = build_counts(
        listed=metrics["listed"], kept=metrics["kept"], skipped=metrics["skipped"],
        duplicates_dropped=metrics["duplicates_dropped"], after_cap=metrics["images_this_run"],
        real_train_counts=metrics["train_real_counts"],
        train_class_counts=metrics["train_class_counts"],
        n_val=metrics["n_val"], n_test=metrics["n_test"],
    )
    env = env_versions()
    common = dict(
        git=git, data_root=data_root, manifest=manifest, version=metrics["feature_version"],
        env=env, counts=counts, metrics=metrics, out_dir=out_dir,
        started_at=result.started_at, finished_at=result.finished_at, run_id=run_id,
    )
    provenance = build_provenance(
        **common, shared_files_unchanged=False,
    )
    run_record = build_run_record(
        **common,
        elapsed_seconds=result.elapsed_seconds,
        fit_seconds=result.fit_seconds,
    )
    schema_check = validate_all(run_record, metrics, provenance)

    shared_after = hash_shared(ROOT)
    shared_unchanged = save_shared_hashes(out_dir / "shared_file_hash_check.md", shared_before, shared_after)
    provenance["shared_files_unchanged"] = shared_unchanged
    write_json(out_dir / "shared_file_hashes_before.json", shared_before)
    write_json(out_dir / "shared_file_hashes_after.json", shared_after)
    write_json(out_dir / "provenance.json", provenance)
    write_json(out_dir / "run_record.json", run_record)
    write_json(out_dir / "schema_validation.json", schema_check)

    summary = build_summary(
        run_id=run_id, manifest=manifest, version=metrics["feature_version"],
        metrics=metrics, counts=counts, schema_check=schema_check,
        shared_files_unchanged=shared_unchanged, git=git,
        started_at=result.started_at, finished_at=result.finished_at,
    )
    write_json(out_dir / "reproduction_summary.json", summary)

    write_json(out_dir / "protected_artifact_hashes.json", collect_hashes(ROOT))
    transcript, clean = git_check(ROOT)
    (out_dir / "protected_artifacts_git_check.txt").write_text(transcript, encoding="utf-8")
    write_json(out_dir / "smoke_test.json", run_smoke(out_dir, data_root))
    print(json.dumps({
        "run_id": run_id,
        "recorded_at": result.finished_at,
        "n_train_real": counts["n_train_real"],
        "shared_files_unchanged": shared_unchanged,
        "protected_paths_clean": clean,
        "summary": summary,
    }, indent=2))


if __name__ == "__main__":
    main()

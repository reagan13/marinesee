"""Lightweight Phase 1 checks that do not require full training.

Determinism is mandatory: absence of manifest_determinism makes all_pass false.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from ml.experiments.seagrass_ml.common.consistency import (  # noqa: E402
    counts_consistency,
    manifest_vs_shared_selection,
)
from ml.experiments.seagrass_ml.common.hashing import read_json  # noqa: E402
from ml.experiments.seagrass_ml.common.manifest import build_manifest  # noqa: E402
from ml.experiments.seagrass_ml.common.schemas import validate  # noqa: E402
from ml.src.dataset_contract import (  # noqa: E402
    SPLIT_SEED,
    TRAIN_VARIANT,
    TRAINABLE_SPECIES,
)
from ml.src.preprocess import list_labeled_images  # noqa: E402
from ml.src.select_frames import select_leaf_frames  # noqa: E402

CHECK_NAMES = (
    "schema_validation_sample",
    "schema_validation_artifacts",
    "counts_consistency",
    "manifest_vs_shared_selection",
    "split_integrity",
    "exact_duplicates_across_splits",
    "manifest_determinism",
)


def test_manifest_determinism(data_root: Path, saved_manifest: dict) -> dict:
    """Two independent builds; compare hashes, files, counts and the saved manifest."""
    kwargs = dict(
        species=TRAINABLE_SPECIES,
        variant=TRAIN_VARIANT,
        max_per_class=400,
        seed=SPLIT_SEED,
        progress=False,
    )
    m1 = build_manifest(data_root, **kwargs)
    m2 = build_manifest(data_root, **kwargs)
    h1, h2 = m1["manifest_sha256"], m2["manifest_sha256"]
    files_same = m1["files"] == m2["files"]
    counts_same = m1["counts"] == m2["counts"]
    splits_same = m1.get("split_fingerprint") == m2.get("split_fingerprint")
    saved_hash = saved_manifest.get("manifest_sha256")
    return {
        "pass": h1 == h2 == saved_hash and files_same and counts_same and splits_same,
        "hash1": h1,
        "hash2": h2,
        "files_same": files_same,
        "counts_same": counts_same,
        "split_fingerprints_same": splits_same,
        "matches_saved_manifest": h1 == saved_hash and h2 == saved_hash,
        "matches_saved_split_fingerprint": (
            m1.get("split_fingerprint") == saved_manifest.get("split_fingerprint")
        ),
        "skip_determinism_used": False,
    }


def test_split_integrity(manifest: dict) -> dict:
    selected = [f for f in manifest["files"] if f["decision"] == "selected"]
    paths = [f["rel_path"] for f in selected]
    no_dupes = len(paths) == len(set(paths))
    splits = [f["split"] for f in selected]
    return {
        "pass": no_dupes and all(s in ("train", "val", "test") for s in splits),
        "selected": len(selected),
        "train": sum(s == "train" for s in splits),
        "val": sum(s == "val" for s in splits),
        "test": sum(s == "test" for s in splits),
        "no_file_in_two_splits": no_dupes,
    }


def test_no_exact_duplicates_across_splits(manifest: dict) -> dict:
    selected = [f for f in manifest["files"] if f["decision"] == "selected"]
    by_hash: dict[str, dict] = {}
    cross = []
    for f in selected:
        h = f["file_sha256"]
        if h in by_hash and by_hash[h]["split"] != f["split"]:
            cross.append((by_hash[h]["rel_path"], f["rel_path"], h))
        else:
            by_hash[h] = f
    return {
        "pass": len(cross) == 0,
        "cross_split_exact_duplicates": cross[:20],
        "count": len(cross),
    }


def _valid_sample() -> tuple[dict, dict, dict]:
    env = {k: "x" for k in ("python", "platform", "numpy", "sklearn", "skimage", "scipy", "PIL", "joblib", "tqdm")}
    counts = {
        "listed": 3, "kept": 3, "skipped": 0, "duplicates_dropped": 0, "after_cap": 3,
        "n_train_real": 1, "n_train_augmented": 1, "n_val": 1, "n_test": 1,
        "train_real_counts": {"a": 1}, "train_class_counts": {"a": 1},
    }
    artifacts = {k: "p" for k in ("model", "label_map", "feature_spec", "metrics", "manifest")}
    params = {"kernel": "rbf", "C": 1.0, "gamma": 0.01}
    run_record = {
        "schema_version": "1.0", "experiment_id": "x", "phase": "phase-01-baseline",
        "owner": "Agent 1", "date": "2026-11-18", "recorded_at": "t", "started_at": "t",
        "finished_at": "t", "commit": "abc", "data_root": "d", "manifest_sha256": "h",
        "split_fingerprint": "f", "seed": 42, "feature_version": "v3",
        "test_access_decision": "D-010",
        "config": {**params, "best_params": params, "max_per_class": 400, "variant": "all",
                   "image_size": 256, "tuning_metric": "val_macro_f1"},
        "changed_factor": "none", "control_id": "BASE-20261106", "command": "c",
        "environment": env, "counts": counts,
        "real_vs_augmented_train_counts": {"real": 1, "augmented_total_train": 1,
                                           "real_by_class": {"a": 1}, "augmented_by_class": {"a": 1}},
        "validation_metrics": {"accuracy": 0.5, "macro_f1": 0.5,
                               "accepted_accuracy": 0.5, "accepted_coverage": 0.5},
        "test_metrics": {"accuracy": 0.5, "macro_f1": 0.5, "accepted_accuracy": 0.5,
                         "accepted_coverage": 0.5, "authorization": "D-010", "note": "n"},
        "threshold": {"value": 0.44, "rule": "r", "study_line_met": False},
        "coverage": {"val": 0.5, "test": 0.5},
        "runtime": {"elapsed_seconds": 1.0, "fit_seconds": 1.0},
        "artifacts": artifacts, "known_limitations": [], "acceptance_status": "ok",
        "recommended_next_action": "n",
    }
    metrics = {
        "kind": "svm", "data_root": "d", "split_seed": 42, "feature_version": "v3",
        "classes": ["a"], "held_out": [], "listed": 3, "kept": 3, "skipped": 0,
        "n_train": 1, "n_val": 1, "n_test": 1, "recorded_at": "t", "started_at": "t",
        "finished_at": "t", "train_accuracy": 1.0, "val_accuracy": 0.5, "test_accuracy": 0.5,
        "train_report": {}, "val_report": {}, "test_report": {}, "confusion_matrix_test": [],
        "train_real_counts": {"a": 1}, "train_class_counts": {"a": 1},
        "best_params": params, "retake_threshold": 0.44,
    }
    provenance = {
        "schema_version": "1.0", "commit": "abc", "branch": "main", "phase": "phase-01-baseline",
        "data_root": "d", "manifest_sha256": "h", "split_fingerprint": "f", "seed": 42,
        "feature_version": "v3", "config": {"max_per_class": 400, "variant": "all",
                                           "image_size": 256, "augment": {}, "selection": {}},
        "counts": counts, "environment": env, "shared_files_unchanged": True,
        "test_access_decision": "D-010", "recorded_at": "t", "started_at": "t", "finished_at": "t",
    }
    return run_record, metrics, provenance


def _schema_result(pairs: list[tuple[dict, str]]) -> dict:
    out = {}
    for instance, name in pairs:
        ok, errors = validate(instance, name)
        out[name.replace(".schema.json", "")] = {"pass": ok, "valid": ok, "errors": errors}
    return {"pass": all(v["pass"] for v in out.values()), "results": out}


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 1 lightweight checks (determinism required).")
    parser.add_argument("--data-root", type=Path, default=ROOT / "assets/species/Seagrass")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    manifest = read_json(args.manifest)
    out_dir = args.out.parent
    sample = _valid_sample()
    results: dict[str, object] = {
        "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "schema_validation_sample": _schema_result(list(zip(sample, (
            "run_record.schema.json", "metrics.schema.json", "provenance.schema.json"
        )))),
        "manifest_determinism": test_manifest_determinism(args.data_root, manifest),
    }

    artifacts = tuple(out_dir / name for name in (
        "run_record.json", "metrics.json", "provenance.json"
    ))
    if all(p.is_file() for p in artifacts):
        records = tuple(read_json(p) for p in artifacts)
        results["schema_validation_artifacts"] = _schema_result(list(zip(records, (
            "run_record.schema.json", "metrics.schema.json", "provenance.schema.json"
        ))))
        results["counts_consistency"] = counts_consistency(records[0]["counts"], manifest["counts"])
        rr = records[0]
        results["test_access"] = {
            "pass": rr.get("test_access_decision") == "D-010"
            and rr["test_metrics"].get("authorization") == "D-010"
            and "not used for tuning" in rr["test_metrics"].get("note", ""),
            "decision": rr.get("test_access_decision"),
            "authorization": rr["test_metrics"].get("authorization"),
            "note": rr["test_metrics"].get("note"),
        }

    results["split_integrity"] = test_split_integrity(manifest)
    results["exact_duplicates_across_splits"] = test_no_exact_duplicates_across_splits(manifest)
    results["manifest_hash"] = manifest.get("manifest_sha256")
    results["split_fingerprint"] = manifest.get("split_fingerprint")
    results["counts"] = manifest.get("counts")

    _, selection = select_leaf_frames(list_labeled_images(args.data_root))
    results["manifest_vs_shared_selection"] = manifest_vs_shared_selection(
        manifest["counts"], selection
    )

    required = CHECK_NAMES + (("test_access",) if "test_access" in results else ())
    results["all_pass"] = all(
        name in results and bool(results[name].get("pass", False)) for name in required
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in results.items() if k != "counts"}, indent=2))


if __name__ == "__main__":
    main()

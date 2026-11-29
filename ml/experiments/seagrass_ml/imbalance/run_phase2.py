"""Phase 2 CLI runner: run the five imbalance conditions on validation only.

Usage:
  python -m ml.experiments.seagrass_ml.imbalance.run_phase2 \
    --data-root assets/species/Seagrass \
    --manifest ml/artifacts/candidates/phase-01/split_manifest.json \
    --out ml/artifacts/candidates/phase-02 --seed 42
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib  # noqa: E402
import numpy as np  # noqa: E402

from ml.experiments.seagrass_ml.baseline.context import (  # noqa: E402
    env_versions,
    git_info,
    utc_stamp,
)
from ml.experiments.seagrass_ml.common.hashing import write_json  # noqa: E402

from . import config  # noqa: E402
from .checks import build_checks  # noqa: E402
from .binding import bind_manifest  # noqa: E402
from .data import load_phase1_reference, prepare_features  # noqa: E402
from .handoff import write_reports  # noqa: E402
from .records import (  # noqa: E402
    build_comparison,
    build_condition_metrics,
    build_manifest_binding,
    build_run_record,
)
from .train import fit_and_evaluate  # noqa: E402
from .treatments import build_treatment  # noqa: E402
from .validate import validate_file  # noqa: E402


def _timestamps(start: datetime, finish: datetime) -> dict[str, str]:
    return {
        "started_at": utc_stamp(start),
        "finished_at": utc_stamp(finish),
        "date": finish.strftime("%Y-%m-%d"),
        "elapsed_seconds": round((finish - start).total_seconds(), 1),
    }


def _command() -> str:
    forwarded = " ".join(sys.argv[1:])
    return f"{sys.executable} -m ml.experiments.seagrass_ml.imbalance.run_phase2 {forwarded}".strip()


def run(args: argparse.Namespace) -> dict:
    if int(args.seed) != config.SEED:
        raise ValueError(f"Phase 2 is frozen to seed {config.SEED}; got {args.seed}")
    data_root = Path(args.data_root).resolve()
    manifest_path = Path(args.manifest).resolve()
    out_dir = Path(args.out).resolve()
    if not data_root.is_dir():
        raise FileNotFoundError(data_root)
    if not manifest_path.is_file():
        raise FileNotFoundError(manifest_path)
    out_dir.mkdir(parents=True, exist_ok=True)

    git = git_info(ROOT)
    environment = env_versions()
    command = _command()
    started = datetime.now(timezone.utc)

    binding = bind_manifest(manifest_path, data_root)
    write_json(out_dir / "manifest_binding.json", build_manifest_binding(binding))
    bundle, cache_info = prepare_features(data_root, binding, out_dir, reuse_cache=not args.no_cache)
    reference = load_phase1_reference()

    results: dict[str, dict] = {}
    for condition in config.CONDITIONS:
        print(f"=== {condition.id} ({condition.kind}) ===", flush=True)
        cond_dir = out_dir / "conditions" / condition.id
        cond_dir.mkdir(parents=True, exist_ok=True)
        condition_start = datetime.now(timezone.utc)
        treatment = build_treatment(condition, bundle)
        evaluation = fit_and_evaluate(
            treatment.x,
            treatment.labels,
            bundle.x_val,
            bundle.val_labels,
            treatment.class_weight,
        )
        condition_finish = datetime.now(timezone.utc)
        timestamps = _timestamps(condition_start, condition_finish)
        metrics = build_condition_metrics(condition, bundle, treatment, evaluation, timestamps)
        model_path = cond_dir / "model.joblib"
        metrics_path = cond_dir / "metrics.json"
        confusion_path = cond_dir / "val_confusion_matrix.json"
        joblib.dump(evaluation["model"], model_path)
        write_json(metrics_path, metrics)
        write_json(
            confusion_path,
            {
                "condition_id": condition.id,
                "labels": metrics["confusion_labels"],
                "matrix": metrics["confusion_matrix_val"],
            },
        )
        artifact_paths = {
            "model": str(model_path),
            "metrics": str(metrics_path),
            "run_record": str(cond_dir / "run_record.json"),
            "val_confusion_matrix": str(confusion_path),
        }
        results[condition.id] = {
            "condition": condition,
            "treatment": treatment,
            "evaluation": evaluation,
            "metrics": metrics,
            "timestamps": timestamps,
            "run_id": f"{condition_start.strftime('%Y%m%dT%H%M%SZ')}-{condition.id}",
            "artifact_paths": artifact_paths,
        }

    # C2 must reproduce the frozen Phase 1 balanced reference.
    c2_f1 = results["C2_balanced"]["metrics"]["validation_metrics"]["macro_f1"]
    c2_acc = results["C2_balanced"]["metrics"]["validation_metrics"]["accuracy"]
    delta_f1 = abs(c2_f1 - config.PHASE1_REFERENCE_MACRO_F1)
    delta_acc = abs(c2_acc - config.PHASE1_REFERENCE_ACCURACY)
    if delta_f1 > 1e-3:
        raise RuntimeError(
            f"C2_balanced does not reproduce Phase 1: val macro F1 {c2_f1!r} vs "
            f"{config.PHASE1_REFERENCE_MACRO_F1!r} (abs delta {delta_f1:.6g} > 1e-3)"
        )
    tolerance = 1e-6 if delta_f1 <= 1e-6 else 1e-3
    c2_check = {
        "reference_val_macro_f1": config.PHASE1_REFERENCE_MACRO_F1,
        "observed_val_macro_f1": c2_f1,
        "abs_delta_macro_f1": delta_f1,
        "reference_val_accuracy": config.PHASE1_REFERENCE_ACCURACY,
        "observed_val_accuracy": c2_acc,
        "abs_delta_accuracy": delta_acc,
        "tolerance": tolerance,
        "exact_within_1e-6": delta_f1 <= 1e-6,
        "pass": delta_f1 <= tolerance,
        "status": "reproduced Phase 1 balanced reference" if delta_f1 <= tolerance else "MISMATCH",
    }

    for condition in config.CONDITIONS:
        item = results[condition.id]
        record = build_run_record(
            condition=condition,
            bundle=bundle,
            treatment=item["treatment"],
            evaluation=item["evaluation"],
            timestamps=item["timestamps"],
            run_id=item["run_id"],
            git=git,
            environment=environment,
            command=command,
            artifact_paths=item["artifact_paths"],
            manifest=binding["manifest"],
            manifest_counts=binding["counts"],
            c2_check=c2_check if condition.id == "C2_balanced" else None,
        )
        write_json(Path(item["artifact_paths"]["run_record"]), record)
        item["record"] = record

    comparison = build_comparison(results, reference)
    write_json(out_dir / "comparison.json", comparison)

    schema_results: dict[str, dict] = {}
    for condition in config.CONDITIONS:
        item = results[condition.id]
        schema_results[condition.id] = {
            "schema_results": {
                "run_record": validate_file(Path(item["artifact_paths"]["run_record"]), "run_record"),
                "metrics": validate_file(Path(item["artifact_paths"]["metrics"]), "metrics"),
            }
        }
    write_json(out_dir / "schema_validation.json", schema_results)

    determinism = {}
    for condition in config.CONDITIONS:
        item = results[condition.id]
        repeat = build_treatment(condition, bundle)
        rerun = fit_and_evaluate(
            repeat.x, repeat.labels, bundle.x_val, bundle.val_labels, repeat.class_weight
        )
        determinism[condition.id] = bool(
            np.array_equal(
                np.asarray(item["evaluation"]["val"]["predictions"]),
                np.asarray(rerun["val"]["predictions"]),
            )
            and np.array_equal(
                np.asarray(item["evaluation"]["train"]["predictions"]),
                np.asarray(rerun["train"]["predictions"]),
            )
        )
    checks = build_checks(
        binding=binding,
        bundle=bundle,
        results=results,
        comparison=comparison,
        schema_results=schema_results,
        extra_checks={"determinism_full_run": all(determinism.values())},
    )
    checks["determinism_per_condition"] = determinism
    checks["feature_cache"] = cache_info
    checks["c2_reproduction"] = c2_check
    write_json(out_dir / "phase2_checks.json", checks)

    finished = datetime.now(timezone.utc)
    summary = {
        "phase": config.PHASE,
        "out_dir": str(out_dir),
        "started_at": utc_stamp(started),
        "finished_at": utc_stamp(finished),
        "cache": cache_info,
        "c2_reproduction": c2_check,
        "winner": comparison["winner"],
        "recommendation": comparison["recommendation"],
        "all_checks_pass": checks["all_pass"],
        "conditions": {
            cid: {
                "val_accuracy": row["val_accuracy"],
                "val_macro_f1": row["val_macro_f1"],
                "delta_vs_control": row["delta_vs_control_macro_f1"],
                "fit_seconds": row["fit_seconds"],
            }
            for cid, row in comparison["conditions"].items()
        },
    }
    write_reports(out_dir=out_dir, summary=summary, git=git)
    write_json(out_dir / "run_summary.json", summary)
    print(json.dumps(summary, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 2 class-imbalance runner (validation only).")
    parser.add_argument("--data-root", type=Path, default=config.DEFAULT_DATA_ROOT)
    parser.add_argument("--manifest", type=Path, default=config.DEFAULT_MANIFEST)
    parser.add_argument("--out", type=Path, default=config.DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=config.SEED)
    parser.add_argument("--no-cache", action="store_true", help="Ignore features_cache.npz and rebuild")
    parser.add_argument("--self-test", action="store_true", help="Run phase-2 self tests and exit")
    args = parser.parse_args()
    if args.self_test:
        from .test_phase2 import run_self_test

        ok = run_self_test()
        raise SystemExit(0 if ok else 1)
    run(args)


if __name__ == "__main__":
    main()

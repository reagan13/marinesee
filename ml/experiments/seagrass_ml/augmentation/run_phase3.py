"""Phase 3 CLI runner: six train-only augmentation conditions, validation only.

Usage:
  python -m ml.experiments.seagrass_ml.augmentation.run_phase3 --self-test
  python -m ml.experiments.seagrass_ml.augmentation.run_phase3 --run-all
  python -m ml.experiments.seagrass_ml.augmentation.run_phase3 --report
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

from ml.experiments.seagrass_ml.baseline.context import env_versions, git_info, utc_stamp  # noqa: E402
from ml.experiments.seagrass_ml.common.hashing import write_json  # noqa: E402
from ml.src.preprocess import load_prepared  # noqa: E402

from . import checks, config, data, records, reproduction  # noqa: E402
from .binding import abs_path, bind_manifest  # noqa: E402
from .comparison import build_comparison  # noqa: E402
from .handoff import write_reports  # noqa: E402
from .policies import plans_for_labels  # noqa: E402
from .train import fit_and_evaluate  # noqa: E402
from .validate import validate_file  # noqa: E402


def _timestamps(start: datetime, finish: datetime) -> dict[str, str]:
    return {
        "started_at": utc_stamp(start),
        "finished_at": utc_stamp(finish),
        "date": finish.strftime("%Y-%m-%d"),
        "elapsed_seconds": round((finish - start).total_seconds(), 1),
    }


def _command() -> str:
    return f"{sys.executable} -m ml.experiments.seagrass_ml.augmentation.run_phase3 {' '.join(sys.argv[1:])}".strip()


def _sample_images(bundle, binding, data_root: Path) -> dict[int, np.ndarray]:
    sources: set[int] = set()
    for plan, _ in plans_for_labels(bundle.train_labels).values():
        sources.update(int(source) for source, _, _ in plan[:3])
        photometric = [int(source) for source, kind, _ in plan if kind in config.PHOTOMETRIC_KINDS]
        sources.update(photometric[:20])
    rows = binding["train_rows"]
    return {
        source: load_prepared(abs_path(data_root, rows[source]["rel_path"]), size=config.IMAGE_SIZE)
        for source in sorted(sources)
    }


def run(args: argparse.Namespace) -> dict:
    if int(args.seed) != config.SEED:
        raise ValueError(f"Phase 3 is frozen to seed {config.SEED}; got {args.seed}")
    data_root = Path(args.data_root).resolve()
    manifest_path = Path(args.manifest).resolve()
    out_dir = Path(args.out).resolve()
    if not data_root.is_dir() or not manifest_path.is_file():
        raise FileNotFoundError(f"data_root={data_root} manifest={manifest_path}")
    out_dir.mkdir(parents=True, exist_ok=True)

    git = git_info(ROOT)
    environment = env_versions()
    command = _command()
    started = datetime.now(timezone.utc)

    binding = bind_manifest(manifest_path, data_root)
    write_json(out_dir / "manifest_binding.json", records.build_manifest_binding(binding))
    bundle, cache_info = data.prepare_features(
        data_root, binding, out_dir, reuse_cache=not args.no_cache
    )
    all_plans = plans_for_labels(bundle.train_labels)
    plans = {cid: item[0] for cid, item in all_plans.items()}
    plan_infos = {cid: item[1] for cid, item in all_plans.items()}

    val_paths = {row["rel_path"].lower() for row in binding["val_rows"]}
    test_paths = {row["rel_path"].lower() for row in binding["test_rows"]}
    condition_check_map = {
        cid: checks.condition_checks(
            config.condition(cid), bundle, plan_infos[cid], plans[cid], val_paths, test_paths
        )
        for cid in config.CONDITION_IDS
    }
    image_map = _sample_images(bundle, binding, data_root)

    results: dict[str, dict] = {}
    for condition in config.CONDITIONS:
        print(f"=== {condition.id} ({condition.family}) ===", flush=True)
        cond_dir = out_dir / "conditions" / condition.id
        cond_dir.mkdir(parents=True, exist_ok=True)
        condition_start = datetime.now(timezone.utc)
        x_train, y_train = bundle.train_arrays(condition.id)
        evaluation = fit_and_evaluate(x_train, y_train, bundle.x_val, bundle.val_labels)
        condition_finish = datetime.now(timezone.utc)
        timestamps = _timestamps(condition_start, condition_finish)

        copy_path = cond_dir / "copy_plan.json"
        write_json(
            copy_path,
            records.copy_plan_document(
                condition,
                records.copy_plan_entries(condition, bundle.extras[condition.id], bundle.train_rel_paths),
                plan_infos[condition.id],
            ),
        )
        model_path = cond_dir / "model.joblib"
        metrics_path = cond_dir / "metrics.json"
        confusion_path = cond_dir / "val_confusion_matrix.json"
        record_path = cond_dir / "run_record.json"
        joblib.dump(evaluation["model"], model_path)
        metrics = records.build_condition_metrics(
            condition=condition,
            bundle=bundle,
            info=plan_infos[condition.id],
            evaluation=evaluation,
            timestamps=timestamps,
            model_path=str(model_path),
        )
        write_json(metrics_path, metrics)
        write_json(
            confusion_path,
            {
                "condition_id": condition.id,
                "labels": metrics["confusion_labels"],
                "matrix": metrics["confusion_matrix_val"],
                "test_access": dict(config.TEST_ACCESS),
            },
        )
        artifacts = {
            "model": str(model_path),
            "metrics": str(metrics_path),
            "run_record": str(record_path),
            "val_confusion_matrix": str(confusion_path),
            "copy_plan": str(copy_path),
        }
        record = records.build_run_record(
            condition=condition,
            bundle=bundle,
            binding=binding,
            info=plan_infos[condition.id],
            evaluation=evaluation,
            timestamps=timestamps,
            run_id=f"{condition_start.strftime('%Y%m%dT%H%M%SZ')}-{condition.id}",
            git=git,
            environment=environment,
            command=command,
            artifact_paths=artifacts,
            condition_checks=condition_check_map[condition.id],
        )
        write_json(record_path, record)
        results[condition.id] = {
            "condition": condition,
            "evaluation": evaluation,
            "metrics": metrics,
            "record": record,
            "timestamps": timestamps,
        }

    a2_reproduction = reproduction.check_reproduction(results[config.CONTROL_ID])
    schema_results = {
        cid: {
            "schema_results": {
                "run_record": validate_file(
                    Path(results[cid]["record"]["artifacts"]["run_record"]), "run_record"
                ),
                "metrics": validate_file(
                    Path(results[cid]["record"]["artifacts"]["metrics"]), "metrics"
                ),
            }
        }
        for cid in config.CONDITION_IDS
    }
    write_json(out_dir / "schema_validation.json", schema_results)

    from .test_phase3 import negative_schema_test

    negative_schema = negative_schema_test()
    comparison = build_comparison(results, a2_reproduction)
    write_json(out_dir / "comparison.json", comparison)
    checks_doc = checks.build_checks(
        binding=binding,
        bundle=bundle,
        plans=plans,
        condition_check_map=condition_check_map,
        results=results,
        comparison=comparison,
        schema_results=schema_results,
        negative_schema=negative_schema,
        a2_reproduction=a2_reproduction,
        data_root=data_root,
        cache_path=out_dir / "features_cache.npz",
        feature_source=cache_info.get("source", "unknown"),
        image_map=image_map,
    )
    write_json(out_dir / "phase3_checks.json", checks_doc)

    finished = datetime.now(timezone.utc)
    summary = {
        "phase": config.PHASE,
        "owner": config.OWNER,
        "out_dir": str(out_dir),
        "started_at": utc_stamp(started),
        "finished_at": utc_stamp(finished),
        "cache": cache_info,
        "commit": git.get("commit", ""),
        "winner": comparison["winner"],
        "recommendation": comparison["recommendation"],
        "all_checks_pass": checks_doc["all_pass"],
        "test_rows_loaded": checks_doc["test_rows_loaded"],
        "conditions": {
            cid: {
                "val_accuracy": row["val_accuracy"],
                "val_macro_f1": row["val_macro_f1"],
                "delta_vs_a1": row["delta_vs_a1_macro_f1"],
                "delta_vs_a2": row["delta_vs_a2_macro_f1"],
                "fit_seconds": row["fit_seconds"],
            }
            for cid, row in comparison["conditions"].items()
        },
    }
    write_json(out_dir / "run_summary.json", summary)
    write_reports(out_dir=out_dir, git=git)
    print(json.dumps(summary, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 3 augmentation runner (validation only).")
    parser.add_argument("--data-root", type=Path, default=config.DEFAULT_DATA_ROOT)
    parser.add_argument("--manifest", type=Path, default=config.DEFAULT_MANIFEST)
    parser.add_argument("--out", type=Path, default=config.DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=config.SEED)
    parser.add_argument("--no-cache", action="store_true", help="Rebuild Phase 3 features from images")
    parser.add_argument("--run-all", action="store_true", help="Run all six conditions (default mode)")
    parser.add_argument("--report", action="store_true", help="Regenerate report from existing artifacts")
    parser.add_argument("--self-test", action="store_true", help="Run Phase 3 self tests and exit")
    args = parser.parse_args()
    if args.self_test:
        from .test_phase3 import run_self_test

        raise SystemExit(0 if run_self_test() else 1)
    if args.report:
        out_dir = Path(args.out).resolve()
        write_reports(out_dir=out_dir, git=git_info(ROOT))
        print(f"report regenerated from {out_dir}")
        return
    run(args)


if __name__ == "__main__":
    main()

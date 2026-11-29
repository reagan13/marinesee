"""Phase 4 CLI runner: twelve feature candidates, validation only.

Usage:
  python -m ml.experiments.seagrass_ml.features.run_phase4 --self-test
  python -m ml.experiments.seagrass_ml.features.run_phase4 --run-all
  python -m ml.experiments.seagrass_ml.features.run_phase4 --report
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib  # noqa: E402
import numpy as np  # noqa: E402

from ml.experiments.seagrass_ml.baseline.context import env_versions, git_info, utc_stamp  # noqa: E402
from ml.experiments.seagrass_ml.common.hashing import write_json  # noqa: E402
from ml.experiments.seagrass_ml.imbalance.binding import bind_manifest  # noqa: E402
from ml.src.augment import augment_rgb  # noqa: E402
from ml.src.preprocess import load_prepared  # noqa: E402

from . import candidates, checks, config, data, modeling, records  # noqa: E402
from .comparison import build_comparison  # noqa: E402
from .handoff import write_reports  # noqa: E402
from .test_phase4 import negative_schema_test  # noqa: E402
from .validate import validate_file  # noqa: E402


def _command() -> str:
    return f"{sys.executable} -m ml.experiments.seagrass_ml.features.run_phase4 {' '.join(sys.argv[1:])}".strip()


def _run_id(condition_id: str, moment: datetime) -> str:
    return f"P4-{condition_id}-{moment.strftime('%Y%m%dT%H%M%SZ')}"


def _feature_parity(bundle: data.FeatureBundle, binding: dict[str, Any], data_root: Path) -> dict[str, Any]:
    train_indices = sorted({0, len(bundle.train_rel_paths) // 2, len(bundle.train_rel_paths) - 1, *bundle.a2_source[:3]})
    val_indices = sorted({0, len(bundle.val_rel_paths) // 2, len(bundle.val_rel_paths) - 1})
    train_images = {
        index: load_prepared(
            data.abs_path(data_root, binding["train_rows"][index]["rel_path"]), size=config.IMAGE_SIZE
        )
        for index in train_indices
    }
    val_images = {
        index: load_prepared(
            data.abs_path(data_root, binding["val_rows"][index]["rel_path"]), size=config.IMAGE_SIZE
        )
        for index in val_indices
    }
    checked: list[tuple[str, bool]] = []

    def compare(name: str, left: np.ndarray, right: np.ndarray) -> None:
        checked.append((name, bool(np.array_equal(np.asarray(left), np.asarray(right)))))

    for index, image in train_images.items():
        compare(f"v3_train_{index}", bundle.x_v3_train_real[index], candidates.extract_source(image, "v3"))
        compare(f"v4_train_{index}", bundle.x_v4_train_real[index], candidates.extract_source(image, "v4_morph"))
        compare(
            f"masked_train_{index}",
            bundle.x_masked_train_real[index],
            candidates.extract_source(image, "v3_masked_bg"),
        )
    for index, image in val_images.items():
        compare(f"v3_val_{index}", bundle.x_v3_val[index], candidates.extract_source(image, "v3"))
        compare(f"v4_val_{index}", bundle.x_v4_val[index], candidates.extract_source(image, "v4_morph"))
        compare(f"masked_val_{index}", bundle.x_masked_val[index], candidates.extract_source(image, "v3_masked_bg"))
    for index in range(min(3, len(bundle.a2_source))):
        source = bundle.a2_source[index]
        image = augment_rgb(train_images[source], bundle.a2_kind[index])
        compare(
            f"v3_a2_{index}",
            bundle.x_v3_train_a2[index],
            candidates.extract_source(image, "v3"),
        )
        compare(
            f"v4_a2_{index}",
            bundle.x_v4_train_a2[index],
            candidates.extract_source(image, "v4_morph"),
        )
        compare(
            f"masked_a2_{index}",
            bundle.x_masked_train_a2[index],
            candidates.extract_source(image, "v3_masked_bg"),
        )
    failures = [name for name, ok in checked if not ok]
    return {
        "checked": len(checked),
        "failures": failures,
        "pass": not failures,
        "indices": {"train": train_indices, "val": val_indices, "a2": list(range(min(3, len(bundle.a2_source))))},
    }


def run(args: argparse.Namespace) -> dict[str, Any]:
    if int(args.seed) != config.SEED:
        raise ValueError(f"Phase 4 is frozen to seed {config.SEED}; got {args.seed}")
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
    write_json(out_dir / "control_reference.json", records.control_reference())
    write_json(
        out_dir / "manifest_binding.json",
        records.manifest_binding(binding, str(data_root), git.get("commit", ""), {}),
    )

    bundle, cache_info = data.build_or_load(
        data_root, binding, out_dir, reuse_cache=not args.no_cache
    )
    write_json(
        out_dir / "manifest_binding.json",
        records.manifest_binding(binding, str(data_root), git.get("commit", ""), cache_info),
    )

    results: list[dict[str, Any]] = []
    record_documents: list[dict[str, Any]] = []
    selector_probes: list[dict[str, Any]] = []
    schema_results: dict[str, Any] = {}
    for condition in config.CONDITIONS:
        condition_dir = out_dir / "conditions" / condition.id
        condition_dir.mkdir(parents=True, exist_ok=True)
        x_train, y_train, x_val, y_val = data.train_and_val(bundle, condition)
        run_started = datetime.now(timezone.utc)
        result = modeling.fit_and_evaluate(condition, x_train, y_train, x_val, y_val)
        result["counts"] = records.counts_document(bundle)
        probe = modeling.selector_train_only_probe(result, x_train, y_train, x_val)
        selector_probes.append({"condition_id": condition.id, **probe})
        results.append(result)

        model_path = condition_dir / "model.joblib"
        feature_spec_path = condition_dir / "feature_spec.json"
        metrics_path = condition_dir / "metrics.json"
        run_path = condition_dir / "run_record.json"
        joblib.dump(result["estimator"], model_path)
        write_json(feature_spec_path, candidates.feature_spec(condition) | result["feature_spec"])
        run_finished = datetime.now(timezone.utc)
        stamps = records.timestamp_fields(run_started, run_finished)
        experiment_id = f"P4-{condition.id}"
        metrics_doc = records.metrics_document(
            condition,
            result,
            bundle,
            experiment_id=experiment_id,
            date=stamps["date"],
            started_at=stamps["started_at"],
            finished_at=stamps["finished_at"],
            environment=environment,
            feature_spec_path=str(feature_spec_path),
        )
        record = records.run_record_document(
            condition,
            result,
            bundle,
            run_id=_run_id(condition.id, run_finished),
            experiment_id=experiment_id,
            date=stamps["date"],
            started_at=stamps["started_at"],
            finished_at=stamps["finished_at"],
            elapsed_seconds=stamps["elapsed_seconds"],
            commit=git.get("commit", ""),
            data_root=str(data_root),
            command=command,
            environment=environment,
            model_path=str(model_path),
            metrics_path=str(metrics_path),
            run_record_path=str(run_path),
            feature_spec_path=str(feature_spec_path),
        )
        write_json(metrics_path, metrics_doc)
        write_json(run_path, record)
        record_documents.extend((record, metrics_doc))
        schema_results[condition.id] = {
            "run_record": validate_file(run_path, "run_record"),
            "metrics": validate_file(metrics_path, "metrics"),
        }
        print(
            f"{condition.id}: val macro F1 {result['validation_metrics']['macro_f1']:.6f} "
            f"acc {result['validation_metrics']['accuracy']:.6f} length {result['feature_spec']['model_input_length']}",
            flush=True,
        )

    comparison = build_comparison(results)
    write_json(out_dir / "comparison.json", comparison)
    control_result = next(result for result in results if result["condition"].id == config.CONTROL_ID)
    control_reproduction = modeling.control_reproduction(control_result, bundle.x_v3_val)
    write_json(out_dir / "control_reproduction.json", control_reproduction)

    parity = _feature_parity(bundle, binding, data_root)
    negative = negative_schema_test()
    checks_doc = checks.build_checks(
        binding=binding,
        bundle=bundle,
        results=results,
        comparison=comparison,
        schema_results=schema_results,
        negative_schema=negative,
        control_reproduction=control_reproduction,
        selector_probes=selector_probes,
        feature_parity=parity,
        record_documents=record_documents,
        data_root=data_root,
        cache_path=out_dir / "features_cache.npz",
        feature_source=cache_info.get("source", "unknown"),
    )
    write_json(out_dir / "phase4_checks.json", checks_doc)

    finished = datetime.now(timezone.utc)
    summary = {
        "phase": config.PHASE,
        "owner": config.OWNER,
        "decision": config.DECISION_RECORD,
        "out_dir": str(out_dir),
        "started_at": utc_stamp(started),
        "finished_at": utc_stamp(finished),
        "cache": cache_info,
        "commit": git.get("commit", ""),
        "winner": comparison["winner"],
        "recommendation": comparison["recommendation"],
        "control_reproduction": control_reproduction["passed"],
        "all_checks_pass": checks_doc["all_pass"],
        "test_rows_loaded": checks_doc["test_rows_loaded"],
        "conditions": {
            cid: {
                "val_accuracy": row["val_accuracy"],
                "val_macro_f1": row["val_macro_f1"],
                "delta_vs_control": row["delta_vs_control_macro_f1"],
                "feature_length": row["feature_length"],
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
    parser = argparse.ArgumentParser(description="Phase 4 feature-engineering runner (validation only).")
    parser.add_argument("--data-root", type=Path, default=config.DEFAULT_DATA_ROOT)
    parser.add_argument("--manifest", type=Path, default=config.DEFAULT_MANIFEST)
    parser.add_argument("--out", type=Path, default=config.DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=config.SEED)
    parser.add_argument("--no-cache", action="store_true", help="Rebuild Phase 4 features from images")
    parser.add_argument("--run-all", action="store_true", help="Run all twelve conditions (default mode)")
    parser.add_argument("--report", action="store_true", help="Regenerate report from existing artifacts")
    parser.add_argument("--self-test", action="store_true", help="Run Phase 4 self tests and exit")
    args = parser.parse_args()
    if args.self_test:
        from .test_phase4 import run_self_test

        raise SystemExit(0 if run_self_test() else 1)
    if args.report:
        out_dir = Path(args.out).resolve()
        write_reports(out_dir=out_dir, git=git_info(ROOT))
        print(f"report regenerated from {out_dir}")
        return
    run(args)


if __name__ == "__main__":
    main()

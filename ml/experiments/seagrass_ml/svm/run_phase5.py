"""Phase 5 CLI: declared SVM search on the approved v3/A2 feature contract.

Usage:
  python -m ml.experiments.seagrass_ml.svm.run_phase5 --self-test
  python -m ml.experiments.seagrass_ml.svm.run_phase5 --run-all
  python -m ml.experiments.seagrass_ml.svm.run_phase5 --report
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
from ml.experiments.seagrass_ml.baseline.context import env_versions, git_info, utc_stamp  # noqa: E402
from ml.experiments.seagrass_ml.common.hashing import write_json  # noqa: E402
from ml.src.dataset_contract import TRAINABLE_SPECIES  # noqa: E402

from . import checks, config, data, modeling, records  # noqa: E402
from .handoff import write_reports  # noqa: E402
from .test_phase5 import run_self_test  # noqa: E402


def _command() -> str:
    return f"{sys.executable} -m ml.experiments.seagrass_ml.svm.run_phase5 {' '.join(sys.argv[1:])}".strip()


def _run_id(candidate_id: str, moment: datetime) -> str:
    return f"P5-{candidate_id}-{moment.strftime('%Y%m%dT%H%M%SZ')}"


def _paths(args: argparse.Namespace) -> tuple[Path, Path, Path, Path]:
    return (
        Path(args.manifest).resolve(),
        Path(args.cache).resolve(),
        Path(args.out).resolve(),
        Path(args.report_path).resolve(),
    )


def run_all(args: argparse.Namespace) -> dict[str, Any]:
    manifest_path, cache_path, out_dir, report_path = _paths(args)
    started = datetime.now(timezone.utc)
    bundle = data.load_bundle(manifest_path, cache_path)
    environment = env_versions()
    git = git_info(ROOT)
    commit = git.get("commit", "")
    data_root = str(Path(args.data_root).resolve())

    out_dir.mkdir(parents=True, exist_ok=True)
    feature_spec_path = out_dir / "feature_spec.json"
    write_json(feature_spec_path, records.FEATURE_SPEC)
    write_json(out_dir / "manifest_binding.json", records.manifest_binding(bundle))
    write_json(
        out_dir / "control_reference.json",
        {
            "control_id": config.CONTROL_ID,
            "source": "Phase 3 A2_current / Phase 4 F0_v3_control",
            "params": config.CONTROL_PARAMS,
            "expected_validation_accuracy": config.CONTROL_VAL_ACCURACY,
            "expected_validation_macro_f1": config.CONTROL_VAL_MACRO_F1,
        },
    )
    declared = config.search_space_document()
    declared["declared_at"] = utc_stamp(started)
    declared["command"] = _command()
    write_json(out_dir / "search_space.json", declared)

    rows: list[dict[str, Any]] = []
    total = len(config.CANDIDATES)
    for index, item in enumerate(config.CANDIDATES, start=1):
        candidate_started = datetime.now(timezone.utc)
        result = modeling.fit_candidate(item, bundle.x_train, bundle.y_train, bundle.x_val, bundle.y_val)
        candidate_finished = datetime.now(timezone.utc)
        row = modeling.row_for(item, result)
        rows.append(row)

        candidate_dir = out_dir / "conditions" / item.id
        candidate_dir.mkdir(parents=True, exist_ok=True)
        metrics_path = candidate_dir / "metrics.json"
        record_path = candidate_dir / "run_record.json"
        write_json(
            metrics_path,
            records.metrics_document(
                item,
                row,
                bundle,
                experiment_id=f"P5-{item.id}",
                date=utc_stamp(candidate_finished)[:10],
                started_at=utc_stamp(candidate_started),
                finished_at=utc_stamp(candidate_finished),
                environment=environment,
                feature_spec_path=str(feature_spec_path),
            ),
        )
        write_json(
            record_path,
            records.run_record_document(
                item,
                row,
                bundle,
                run_id=_run_id(item.id, candidate_started),
                experiment_id=f"P5-{item.id}",
                date=utc_stamp(candidate_finished)[:10],
                started_at=utc_stamp(candidate_started),
                finished_at=utc_stamp(candidate_finished),
                commit=commit,
                data_root=data_root,
                command=_command(),
                environment=environment,
                model_path=None,
                metrics_path=str(metrics_path),
                artifacts={
                    "run_record": str(record_path),
                    "metrics": str(metrics_path),
                    "search_space": str(out_dir / "search_space.json"),
                    "search_results": str(out_dir / "search_results.json"),
                },
            ),
        )
        print(
            f"[{index:02d}/{total}] {item.id}: val macro F1={row['val_macro_f1']:.6f} "
            f"acc={row['val_accuracy']:.6f} gap={row['gap_macro_f1']:.6f}",
            flush=True,
        )

    write_json(out_dir / "search_results.json", records.search_results_document(rows))
    control_row = next(row for row in rows if row["candidate_id"] == config.CONTROL_ID)
    winner_row = modeling.select_best(rows)
    comparison = modeling.comparison_document(rows, control_row, winner_row)
    write_json(out_dir / "comparison.json", comparison)

    winner_item = config.candidate(str(winner_row["candidate_id"]))
    winner_started = datetime.now(timezone.utc)
    winner_result = modeling.fit_probability_winner(
        winner_item, bundle.x_train, bundle.y_train, bundle.x_val, bundle.y_val
    )
    winner_finished = datetime.now(timezone.utc)
    winner_row = modeling.row_for(winner_item, winner_result)
    threshold = winner_result["threshold"]

    winner_dir = out_dir / "winner"
    winner_dir.mkdir(parents=True, exist_ok=True)
    model_path = winner_dir / "model.joblib"
    joblib.dump(winner_result["estimator"], model_path)
    write_json(winner_dir / "feature_spec.json", records.FEATURE_SPEC)
    write_json(
        winner_dir / "label_map.json",
        {str(index): slug for index, slug in enumerate(TRAINABLE_SPECIES)},
    )
    winner_metrics_path = winner_dir / "metrics.json"
    winner_record_path = winner_dir / "run_record.json"
    write_json(winner_dir / "threshold.json", threshold)
    write_json(
        winner_metrics_path,
        records.metrics_document(
            winner_item,
            winner_row,
            bundle,
            experiment_id=f"P5-WINNER-{winner_item.id}",
            date=utc_stamp(winner_finished)[:10],
            started_at=utc_stamp(winner_started),
            finished_at=utc_stamp(winner_finished),
            environment=environment,
            feature_spec_path=str(winner_dir / "feature_spec.json"),
            probability=True,
            threshold=threshold,
        ),
    )
    write_json(
        winner_record_path,
        records.run_record_document(
            winner_item,
            winner_row,
            bundle,
            run_id=_run_id(f"WINNER-{winner_item.id}", winner_started),
            experiment_id=f"P5-WINNER-{winner_item.id}",
            date=utc_stamp(winner_finished)[:10],
            started_at=utc_stamp(winner_started),
            finished_at=utc_stamp(winner_finished),
            commit=commit,
            data_root=data_root,
            command=_command(),
            environment=environment,
            model_path=str(model_path),
            metrics_path=str(winner_metrics_path),
            artifacts={
                "model": str(model_path),
                "label_map": str(winner_dir / "label_map.json"),
                "feature_spec": str(winner_dir / "feature_spec.json"),
                "metrics": str(winner_metrics_path),
                "threshold": str(winner_dir / "threshold.json"),
                "run_record": str(winner_record_path),
            },
            probability=True,
            threshold=threshold,
        ),
    )

    finished = datetime.now(timezone.utc)
    checks_doc = checks.build_checks(bundle, rows, out_dir, environment)
    write_json(out_dir / "checks.json", checks_doc)

    summary = {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "decision": config.DECISION_RECORD,
        "date": utc_stamp(finished)[:10],
        "started_at": utc_stamp(started),
        "finished_at": utc_stamp(finished),
        "commit": commit,
        "branch": git.get("branch", ""),
        "data_root": data_root,
        "command": _command(),
        "feature_version": config.FEATURE_VERSION,
        "feature_length": config.FEATURE_LENGTH,
        "augmentation_control": config.AUGMENTATION_CONTROL,
        "candidate_count": len(rows),
        "control_id": config.CONTROL_ID,
        "winner_id": winner_item.id,
        "winner_params": winner_item.params,
        "control_metrics": {
            "val_accuracy": control_row["val_accuracy"],
            "val_macro_f1": control_row["val_macro_f1"],
            "gap_macro_f1": control_row["gap_macro_f1"],
        },
        "winner_metrics": {
            "val_accuracy": winner_row["val_accuracy"],
            "val_macro_f1": winner_row["val_macro_f1"],
            "gap_macro_f1": winner_row["gap_macro_f1"],
        },
        "delta_macro_f1": comparison["delta_macro_f1"],
        "delta_accuracy": comparison["delta_accuracy"],
        "materially_better": comparison["materially_better"],
        "stability_ok": comparison["stability_ok"],
        "promote": comparison["promote"],
        "no_improvement": comparison["no_improvement"],
        "threshold": threshold,
        "test_access": dict(config.TEST_ACCESS),
        "test_rows_counted": bundle.counts["test_counted"],
        "test_rows_loaded": 0,
        "all_checks_pass": checks_doc["all_pass"],
        "failed_checks": checks_doc["failed"],
        "environment": environment,
        "artifacts": {
            "search_space": str(out_dir / "search_space.json"),
            "search_results": str(out_dir / "search_results.json"),
            "comparison": str(out_dir / "comparison.json"),
            "checks": str(out_dir / "checks.json"),
            "manifest_binding": str(out_dir / "manifest_binding.json"),
            "winner": str(winner_dir),
            "report": str(report_path),
        },
    }
    write_json(out_dir / "run_summary.json", summary)
    reports = write_reports(out_dir, report_path)
    summary["reports"] = reports
    write_json(out_dir / "run_summary.json", summary)
    print(
        f"winner {winner_item.id}: val macro F1={winner_row['val_macro_f1']:.6f} "
        f"delta={comparison['delta_macro_f1']:.6f} promote={comparison['promote']} "
        f"all_pass={checks_doc['all_pass']}",
        flush=True,
    )
    print(f"report {report_path}", flush=True)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--run-all", action="store_true")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--manifest", default=str(config.DEFAULT_MANIFEST))
    parser.add_argument("--cache", default=str(config.PHASE4_CACHE))
    parser.add_argument("--data-root", default=str(config.DEFAULT_DATA_ROOT))
    parser.add_argument("--out", default=str(config.DEFAULT_OUT))
    parser.add_argument("--report-path", default=str(config.REPORT_PATH))
    args = parser.parse_args(argv)

    if args.self_test:
        ok = run_self_test()
        print(f"phase5 self-test {'PASS' if ok else 'FAIL'}")
        return 0 if ok else 1
    if args.report:
        out_dir = Path(args.out).resolve()
        summary_path = out_dir / "run_summary.json"
        if not summary_path.is_file():
            raise FileNotFoundError(f"run summary not found: {summary_path}")
        reports = write_reports(out_dir, Path(args.report_path).resolve())
        print(json.dumps(reports, indent=2))
        return 0

    summary = run_all(args)
    return 0 if summary["all_checks_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

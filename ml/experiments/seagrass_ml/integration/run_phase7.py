"""Build and validate the Phase 7 v3 artifact, then write the report."""

from __future__ import annotations

import json
from ml.experiments.seagrass_ml.evaluation.data import sha256_file

from . import config
from .package import build_artifact
from .report import write_report
from .verify import baseline_hashes, verify


def main() -> None:
    baseline = baseline_hashes()
    artifact = build_artifact()
    checks = verify(artifact, baseline)
    report = write_report(artifact, checks)

    summary = {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "owner": config.OWNER,
        "status": "COMPLETE" if checks["all_pass"] else "FAILED",
        "artifact_dir": str(config.ARTIFACT_DIR),
        "model_sha256": artifact["model_sha256"],
        "source_freeze_sha256": artifact["source_freeze_sha256"],
        "all_checks_pass": checks["all_pass"],
        "official_test_rerun": False,
        "default_model_preference": "v2",
        "report": str(config.REPORT_PATH),
        "report_sha256": sha256_file(report),
        "checks_sha256": sha256_file(config.ARTIFACT_DIR / "checks.json"),
        "artifact_manifest_sha256": sha256_file(config.ARTIFACT_DIR / "artifact_manifest.json"),
    }
    (config.ARTIFACT_DIR / "run_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    if not checks["all_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()


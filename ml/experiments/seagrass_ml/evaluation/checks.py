"""Phase 6 consistency checks; no test metrics are allowed."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from . import config
from .comparison import rank_candidates
from .data import sha256_file
from .freeze import canonical_hash

FORBIDDEN_KEYS = {"test_metrics", "test_accuracy", "test_macro_f1", "test_per_class", "x_test"}


def _walk_keys(value: Any, prefix: str = "") -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            if str(key).lower() in FORBIDDEN_KEYS:
                found.append(path)
            found.extend(_walk_keys(item, path))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(_walk_keys(item, f"{prefix}[{index}]"))
    return found


def _git_shared_changes() -> list[str]:
    try:
        result = subprocess.run(
            ["git", "diff", "--name-only", "--", "ml/src"],
            cwd=config.ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return ["unavailable"]
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def run_checks(
    comparison: dict[str, Any],
    frozen: dict[str, Any],
    out_dir: Path,
    report_path: Path,
) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def add(name: str, passed: bool, detail: Any = None) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    candidate_ids = [row["id"] for row in comparison["candidates"]]
    add("candidate_count", len(candidate_ids) == len(config.CANDIDATES), len(candidate_ids))
    add("all_approved_candidates_present", set(candidate_ids) == set(config.CANDIDATE_IDS), candidate_ids)
    add("candidate_flags_empty", all(not row["flags"] for row in comparison["candidates"]), {
        row["id"]: row["flags"] for row in comparison["candidates"] if row["flags"]
    })
    add(
        "same_validation_manifest",
        all(
            row["manifest_sha256"] == config.EXPECTED_MANIFEST_SHA256
            and row["split_fingerprint"] == config.EXPECTED_SPLIT_FINGERPRINT
            for row in comparison["candidates"]
        ),
    )
    reranked = [row["id"] for row in rank_candidates(comparison["candidates"])]
    add("ranking_deterministic", reranked == comparison["ranking"], reranked)
    add("selected_matches_ranking", comparison["selected"] == comparison["ranking"][0], comparison["selected"])
    add("selected_control", comparison["selected"] == config.CONTROL_ID, comparison["selected"])
    add("test_locked", comparison["test_access"].get("accessed") is False)
    add("official_test_pending", frozen["official_test"].get("status") == "PENDING", frozen["official_test"])
    payload = {key: value for key, value in frozen.items() if key != "freeze_sha256"}
    add("freeze_hash", canonical_hash(payload) == frozen.get("freeze_sha256"))
    frozen_model = Path(frozen["artifacts"]["model"]["frozen_path"])
    add("frozen_model_exists", frozen_model.is_file(), str(frozen_model))
    if frozen_model.is_file():
        add(
            "frozen_model_hash",
            sha256_file(frozen_model) == frozen["artifacts"]["model"]["sha256"],
        )
    add("frozen_threshold", frozen["selected_config"]["retake_threshold"] == 0.44, frozen["selected_config"]["retake_threshold"])
    forbidden = _walk_keys(comparison) + _walk_keys(frozen)
    add("no_test_metrics", not forbidden, forbidden)
    shared = _git_shared_changes()
    add("shared_ml_src_unchanged", shared == [], shared)
    add("report_exists", report_path.is_file(), str(report_path))
    if report_path.is_file():
        text = report_path.read_text(encoding="utf-8")
        add("report_selected_id", config.CONTROL_ID in text)
        add("report_has_freeze_hash", str(frozen["freeze_sha256"]) in text)
        add("report_test_pending", "test" in text.lower() and "locked" in text.lower())
    add("evidence_dir", out_dir.is_dir(), str(out_dir))
    failed = [check for check in checks if not check["passed"]]
    return {
        "schema_version": config.SCHEMA_VERSION,
        "phase": config.PHASE,
        "all_pass": not failed,
        "checks": checks,
        "failed": [check["name"] for check in failed],
    }

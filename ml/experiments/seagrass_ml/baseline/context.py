"""UTC timestamps, environment versions and git context for Phase 1 records."""

from __future__ import annotations

import platform
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path


def utc_stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_stamp(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def finish_from_start(started_at: str, elapsed_seconds: float) -> str:
    """Derive the finish timestamp from the original run's start and duration."""
    return utc_stamp(parse_stamp(started_at) + timedelta(seconds=float(elapsed_seconds)))


def env_versions() -> dict[str, str]:
    info = {"python": platform.python_version(), "platform": platform.platform()}
    for name in ("numpy", "sklearn", "skimage", "scipy", "PIL", "joblib", "tqdm"):
        try:
            module = __import__(name)
        except Exception:
            continue
        info[name] = str(getattr(module, "__version__", None) or getattr(module, "PILLOW_VERSION", ""))
    return info


def git_info(repo: Path) -> dict[str, str]:
    def run(args: list[str]) -> str:
        try:
            return subprocess.check_output(args, cwd=repo, text=True, stderr=subprocess.DEVNULL).strip()
        except Exception:
            return ""

    return {
        "commit": run(["git", "rev-parse", "HEAD"]),
        "branch": run(["git", "branch", "--show-current"]),
        "status_short": run(["git", "status", "--short"]),
    }

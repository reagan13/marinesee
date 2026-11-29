"""Publish Phase 4 files atomically and verify persisted artifact hashes."""

import json
import os
import shutil
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

import joblib

from phase4_inputs import sha256


@contextmanager
def atomic_output(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
        temporary = Path(handle.name)
    try:
        yield temporary
        with temporary.open("r+b") as handle:
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def write_json(path, value):
    with atomic_output(path) as temporary:
        temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(path.read_bytes())


def save_pipeline(path, pipeline):
    with atomic_output(path) as temporary:
        joblib.dump(pipeline, temporary, compress=3)


def copy_artifact(source, destination):
    with atomic_output(destination) as temporary:
        shutil.copyfile(source, temporary)


def read_candidate(directory, expected):
    try:
        record = read_json(directory / "result.json")
        if any(record[key] != value for key, value in expected.items()):
            return None
        if sha256(directory / "pipeline.joblib") == record["pipeline_sha256"]:
            return record
    except (FileNotFoundError, ValueError, TypeError, KeyError):
        pass
    return None

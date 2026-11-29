"""Local JSON-Schema validator for phase-scoped Phase 2 artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema

SCHEMA_DIR = Path(__file__).resolve().parent / "schemas"
SCHEMA_FILES = {
    "run_record": "phase2_run_record.schema.json",
    "metrics": "phase2_metrics.schema.json",
}


def load_schema(name: str) -> dict[str, Any]:
    if name not in SCHEMA_FILES:
        raise KeyError(name)
    return json.loads((SCHEMA_DIR / SCHEMA_FILES[name]).read_text(encoding="utf-8"))


def validate_document(instance: dict[str, Any], name: str) -> dict[str, Any]:
    schema = load_schema(name)
    validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(instance), key=lambda error: list(error.path))
    return {
        "valid": not errors,
        "errors": [f"{'/'.join(str(p) for p in e.path)}: {e.message}" for e in errors],
    }


def validate_file(path: Path, name: str) -> dict[str, Any]:
    instance = json.loads(path.read_text(encoding="utf-8"))
    result = validate_document(instance, name)
    result["path"] = str(path)
    return result

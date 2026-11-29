from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SCHEMAS_DIR = Path(__file__).resolve().parent / "schemas"


def _load(name: str) -> dict:
    return json.loads((SCHEMAS_DIR / name).read_text(encoding="utf-8"))


def _type_ok(value: Any, spec: str) -> bool:
    if spec == "string":
        return isinstance(value, str)
    if spec == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if spec == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if spec == "boolean":
        return isinstance(value, bool)
    if spec == "array":
        return isinstance(value, list)
    if spec == "object":
        return isinstance(value, dict)
    if spec == "null":
        return value is None
    return True


def _validate_object(obj: Any, schema: dict, path: str = "$") -> list[str]:
    errors: list[str] = []
    if schema.get("type") == "object":
        if not isinstance(obj, dict):
            return [f"{path}: expected object"]
        req = schema.get("required", [])
        for key in req:
            if key not in obj:
                errors.append(f"{path}: missing required '{key}'")
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties")
        for key, val in obj.items():
            if key in props:
                errors.extend(_validate_value(val, props[key], f"{path}.{key}"))
            elif isinstance(extra, dict):
                errors.extend(_validate_value(val, extra, f"{path}.{key}"))
        return errors
    return _validate_value(obj, schema, path)


def _validate_value(val: Any, schema: dict, path: str) -> list[str]:
    errors: list[str] = []
    t = schema.get("type")
    if isinstance(t, list):
        if not any(_type_ok(val, x) for x in t):
            errors.append(f"{path}: expected one of types {t}")
            return errors
        # if object type included and is dict, validate object constraints
        if "object" in t and isinstance(val, dict):
            errors.extend(_validate_object(val, {**schema, "type": "object"}, path))
        if "array" in t and isinstance(val, list):
            item_schema = schema.get("items")
            if item_schema:
                for i, item in enumerate(val):
                    errors.extend(_validate_value(item, item_schema, f"{path}[{i}]"))
        return errors
    if t is not None and not _type_ok(val, t):
        errors.append(f"{path}: expected {t}")
        return errors
    if t == "object":
        errors.extend(_validate_object(val, schema, path))
    if t == "array":
        item_schema = schema.get("items")
        if item_schema:
            for i, item in enumerate(val):
                errors.extend(_validate_value(item, item_schema, f"{path}[{i}]"))
    if "enum" in schema and val not in schema["enum"]:
        errors.append(f"{path}: value not in enum")
    return errors


def validate(instance: dict, schema_name: str) -> tuple[bool, list[str]]:
    schema = _load(schema_name)
    errors = _validate_object(instance, schema)
    return (len(errors) == 0, errors)


def validate_all(run_record: dict, metrics: dict, provenance: dict) -> dict[str, Any]:
    out = {}
    for name, inst, schema in [
        ("run_record", run_record, "run_record.schema.json"),
        ("metrics", metrics, "metrics.schema.json"),
        ("provenance", provenance, "provenance.schema.json"),
    ]:
        ok, errs = validate(inst, schema)
        out[name] = {"valid": ok, "errors": errs}
    return out

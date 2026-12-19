"""Minimal JSON-schema-subset validator for tool arguments (no extra dependencies)."""

from __future__ import annotations

import re
from typing import Any

_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "array": (list,),
    "object": (dict,),
}


def validate_arguments(schema: dict[str, Any], payload: Any) -> tuple[dict[str, Any], list[str]]:
    """Validate ``payload`` against ``schema``; returns (args_with_defaults, errors).

    Supported: type, required, properties, additionalProperties=false, enum, minimum,
    maximum, minLength, maxLength, pattern, default, items (simple), maxItems.
    """
    if not isinstance(payload, dict):
        return {}, ["arguments must be an object"]
    errors: list[str] = []
    props: dict[str, Any] = schema.get("properties", {})
    result: dict[str, Any] = {}

    for name in schema.get("required", []):
        if name not in payload:
            errors.append(f"missing required argument '{name}'")
    if schema.get("additionalProperties") is False:
        for name in payload:
            if name not in props:
                errors.append(f"unexpected argument '{name}'")

    for name, spec in props.items():
        if name in payload:
            value = payload[name]
            errors.extend(_check(name, spec, value))
            result[name] = value
        elif "default" in spec:
            result[name] = spec["default"]
    return result, errors


def _check(name: str, spec: dict[str, Any], value: Any) -> list[str]:
    errs: list[str] = []
    expected = spec.get("type")
    if expected:
        allowed = _TYPES.get(expected, ())
        is_bool = isinstance(value, bool)
        if expected in ("integer", "number") and is_bool:
            return [f"'{name}' must be {expected}"]
        if expected != "boolean" and is_bool and bool in allowed:
            return [f"'{name}' must be {expected}"]
        if not isinstance(value, allowed):
            return [f"'{name}' must be {expected}"]
    if "enum" in spec and value not in spec["enum"]:
        errs.append(f"'{name}' must be one of {spec['enum']}")
    if isinstance(value, str):
        if "minLength" in spec and len(value) < spec["minLength"]:
            errs.append(f"'{name}' is too short")
        if "maxLength" in spec and len(value) > spec["maxLength"]:
            errs.append(f"'{name}' is too long")
        if "pattern" in spec and not re.fullmatch(spec["pattern"], value):
            errs.append(f"'{name}' has invalid format")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in spec and value < spec["minimum"]:
            errs.append(f"'{name}' must be >= {spec['minimum']}")
        if "maximum" in spec and value > spec["maximum"]:
            errs.append(f"'{name}' must be <= {spec['maximum']}")
    if isinstance(value, list):
        if "maxItems" in spec and len(value) > spec["maxItems"]:
            errs.append(f"'{name}' has too many items")
        item_spec = spec.get("items")
        if item_spec:
            for i, item in enumerate(value):
                errs.extend(_check(f"{name}[{i}]", item_spec, item))
    return errs


__all__ = ["validate_arguments"]

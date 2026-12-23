"""Checks tool arguments against their JSON schema and says in plain words what to change."""

from __future__ import annotations

import contextlib
import json
import re
from collections.abc import Mapping
from typing import Any

_TYPES: dict[str, type[Any]] = {"string": str, "integer": int, "array": list, "boolean": bool}
_WORDS = {"string": "text", "integer": "a whole number", "array": "a list", "boolean": "true or false"}


class ArgumentError(ValueError):
    """The message lists every problem, so that one new attempt is enough."""


def check(arguments: Mapping[str, Any], schema: Mapping[str, Any]) -> dict[str, Any]:
    """The arguments, with numbers and lists that were sent as text converted."""
    properties: Mapping[str, Any] = schema.get("properties", {})
    required = schema.get("required", ())
    problems = [f"{name} is required." for name in required if arguments.get(name) is None]
    checked = {}
    for name, value in arguments.items():
        if name not in properties:
            # Ignoring it would answer another question than the one that was asked.
            problems.append(f"{name} is not an argument of this tool.")
            continue
        if value is None:  # The same as leaving it out.
            continue
        try:
            checked[name] = _value(value, properties[name])
        except ArgumentError as error:
            problems.append(f"{name} {error}.")
    if problems:
        raise ArgumentError(" ".join(problems) + f" This tool takes: {', '.join(properties)}.")
    return checked


def _value(value: Any, rule: Mapping[str, Any]) -> Any:
    options = rule.get("anyOf")
    if options:
        inner = next(option for option in options if option != {"type": "null"})
        rule = {**inner, "description": rule.get("description", "")}
    kind = rule.get("type", "string")
    value = _converted(value, kind)
    if not isinstance(value, _TYPES[kind]) or (kind == "integer" and isinstance(value, bool)):
        raise ArgumentError(f"must be {_WORDS[kind]}")
    if "enum" in rule and value not in rule["enum"]:
        raise ArgumentError(f"must be one of: {', '.join(rule['enum'])}")
    if kind == "integer":
        low, high = rule.get("minimum"), rule.get("maximum")
        if (low is not None and value < low) or (high is not None and value > high):
            raise ArgumentError(f"must be {low} or more" if high is None else f"must be from {low} to {high}")
    if kind == "string":
        if len(value) < rule.get("minLength", 0):
            raise ArgumentError(f"must have at least {rule['minLength']} characters")
        if len(value) > rule.get("maxLength", len(value)):
            raise ArgumentError(f"must have at most {rule['maxLength']} characters")
        if "pattern" in rule and not re.search(rule["pattern"], value):
            raise ArgumentError(f"has the wrong form. {rule.get('description', '')}".rstrip(". "))
    if kind == "array":
        if len(value) < rule.get("minItems", 0):
            raise ArgumentError(f"must have at least {rule['minItems']} entry")
        if len(value) > rule.get("maxItems", len(value)):
            raise ArgumentError(f"must have at most {rule['maxItems']} entries")
        return [_value(entry, rule.get("items", {})) for entry in value]
    return value


def _converted(value: Any, kind: str) -> Any:
    """Models sometimes send `"2024"` for 2024, and one text or a JSON text for a list."""
    if isinstance(value, str):
        if kind == "integer" and re.fullmatch(r"\d+", value.strip()):
            return int(value)
        if kind == "array":
            with contextlib.suppress(ValueError):
                parsed = json.loads(value)
                if isinstance(parsed, list):
                    return parsed
            return [value]
    if kind == "string" and isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return value

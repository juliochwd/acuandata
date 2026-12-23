"""Short ways to write the JSON schemas of tool arguments, and schemas made from the types of the results."""

from __future__ import annotations

from typing import Any, Union, get_args, get_origin, get_type_hints

_NAMES = {str: "string", int: "integer", float: "number", bool: "boolean", type(None): "null"}


def text(description: str, **rules: Any) -> dict[str, Any]:
    return {"type": "string", "description": description, **rules}


def whole(description: str, **rules: Any) -> dict[str, Any]:
    return {"type": "integer", "description": description, **rules}


def flag(description: str, *, default: bool) -> dict[str, Any]:
    return {"type": "boolean", "description": description, "default": default}


def choice(description: str, *options: str, **rules: Any) -> dict[str, Any]:
    return {"type": "string", "enum": list(options), "description": description, **rules}


def texts(description: str, *options: str, **rules: Any) -> dict[str, Any]:
    """A list of texts, each one of the options if there are any."""
    entry = {"type": "string", "enum": list(options)} if options else {"type": "string"}
    return {"type": "array", "items": entry, "description": description, **rules}


def arguments(required: tuple[str, ...], **properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(required),
        "additionalProperties": False,
    }


def result(kind: Any) -> dict[str, Any]:
    """The schema of a type used in `bps_core.models`: typed dictionaries, lists, unions and plain values."""
    if kind in _NAMES:
        return {"type": _NAMES[kind]}
    if get_origin(kind) is list:
        return {"type": "array", "items": result(get_args(kind)[0])}
    if get_origin(kind) is Union:
        return {"anyOf": [result(option) for option in get_args(kind)]}
    fields = get_type_hints(kind)
    return {
        "type": "object",
        "properties": {name: result(value) for name, value in fields.items()},
        "required": list(fields),
    }

"""Checking of tool arguments."""

from __future__ import annotations

from typing import Any

import pytest

from arguments import ArgumentError, check

SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["ref"],
    "properties": {
        "ref": {"type": "string", "minLength": 2, "maxLength": 5},
        "kind": {"enum": ["a", "b"], "type": "string"},
        "limit": {"type": "integer", "minimum": 1, "maximum": 10},
        "offset": {"type": "integer", "minimum": 0},
        "rows": {"anyOf": [{"type": "array", "items": {"type": "string"}}, {"type": "null"}]},
        "codes": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 2},
        "day": {
            "anyOf": [{"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"}, {"type": "null"}],
            "description": "Date, YYYY-MM-DD.",
        },
        "full": {"type": "boolean"},
    },
}


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ({"rows": None, "day": None}, {}),
        ({"limit": "7"}, {"limit": 7}),
        ({"rows": "Malang"}, {"rows": ["Malang"]}),
        ({"codes": '["09", 18]'}, {"codes": ["09", "18"]}),
        ({"full": True, "kind": "b", "day": "2026-12-23"}, {"full": True, "kind": "b", "day": "2026-12-23"}),
    ],
)
def test_usable_values_are_converted(given: dict[str, Any], expected: dict[str, Any]) -> None:
    assert check({"ref": "ok", **given}, SCHEMA) == {"ref": "ok", **expected}


@pytest.mark.parametrize(
    ("given", "message"),
    [
        ({"year": 2024}, "year is not an argument of this tool"),
        ({"ref": "x"}, "ref must have at least 2 characters"),
        ({"ref": "toolong"}, "ref must have at most 5 characters"),
        ({"kind": "c"}, "kind must be one of: a, b"),
        ({"limit": 11}, "limit must be from 1 to 10"),
        ({"offset": -1}, "offset must be 0 or more"),
        ({"limit": True}, "limit must be a whole number"),
        ({"limit": 2.5}, "limit must be a whole number"),
        ({"rows": {"a": 1}}, "rows must be a list"),
        ({"rows": [None]}, "rows must be text"),
        ({"codes": []}, "codes must have at least 1 entry"),
        ({"codes": ["1", "2", "3"]}, "codes must have at most 2 entries"),
        ({"day": "2024"}, "day has the wrong form. Date, YYYY-MM-DD."),
        ({"full": "yes"}, "full must be true or false"),
    ],
)
def test_problems_are_named(given: dict[str, Any], message: str) -> None:
    with pytest.raises(ArgumentError, match="This tool takes: ref, kind") as caught:
        check({"ref": "ok", **given}, SCHEMA)
    assert message in str(caught.value)


def test_all_problems_come_at_once() -> None:
    with pytest.raises(ArgumentError, match=r"ref is required\. limit must be from 1 to 10\."):
        check({"limit": 0}, SCHEMA)

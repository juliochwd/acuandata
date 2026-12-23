"""The recorded answers for `claude plugin eval` are those of the server. `pytest --record` renews them.

An evaluation gets neither the network nor a key, so its cases read these files instead of asking BPS.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import server
from bps_core.service import Service
from mcp_stdio import ToolFailure

EVALS = Path(__file__).parent.parent / "plugins" / "acuandata" / "evals"
CONCEPT = "persentase-penduduk-miskin"
GINI = {"ref": "var:0000:98", "rows": ["Indonesia"], "start_year": 2025}
BOGOR = "var:3201:61"
# The first folder answers every case. A case with a folder of its own takes its answers from there first.
ANSWERS: dict[str, dict[str, dict[str, Any]]] = {
    ".": {
        "bps_search": {"query": "persentase penduduk miskin menurut provinsi"},
        "bps_lookup": {"kind": "concept", "text": "persentase penduduk miskin"},
        "bps_describe": {"ref": "var:0000:192"},
        "bps_get_data": {"ref": "var:0000:192", "rows": ["Jawa Timur"], "start_year": 2025, "end_year": 2025},
        "bps_get_document": {"ref": f"concept:{CONCEPT}"},
    },
    "village-figure-does-not-exist": {
        "bps_search": {"query": "penduduk miskin", "region": "Kabupaten Bogor"},
        "bps_lookup": {"kind": "region", "text": "Sukamaju"},
        "bps_describe": {"ref": BOGOR},
        "bps_get_data": {"ref": BOGOR, "start_year": 2024, "end_year": 2024},
    },
    "manuscript-paragraph": {
        "bps_search": {"query": "gini ratio"},
        "bps_lookup": {"kind": "concept", "text": "gini ratio"},
        "bps_describe": {"ref": "var:0000:98"},
        "bps_get_data": GINI,
        "bps_get_document": {"ref": "concept:gini-ratio"},
    },
}


def compare(file: Path, expected: str, record: bool) -> None:
    if record:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(expected, encoding="utf-8")
    assert file.read_text(encoding="utf-8") == expected, f"{file.name} is out of date. Run: pytest --record"


def compact(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


@pytest.mark.parametrize("case", ANSWERS)
def test_recorded_answers_are_those_of_the_server(
    case: str, service: Service, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> None:
    monkeypatch.setattr(server, "service", service)
    tools = {tool.name: tool for tool in server.TOOLS}
    for name, arguments in ANSWERS[case].items():
        head = "type: fixed"
        try:
            body = compact(tools[name].call(**arguments))
        except ToolFailure as failure:
            head, body = "error: true", str(failure)
        assert "{{" not in body  # The evaluation would read this as a place to fill in.
        file = EVALS / case / "mocks" / "acuandata" / f"{name}.md"
        compare(file, f"---\n{head}\n---\n\n{body}\n", request.config.getoption("--record"))


def test_recorded_tools_are_those_of_the_server(request: pytest.FixtureRequest) -> None:
    # Without the schemas of results, because a recorded answer is text only.
    tools = [{k: v for k, v in tool.described().items() if k != "outputSchema"} for tool in server.TOOLS]
    text = json.dumps({"tools": tools}, ensure_ascii=False, indent=1) + "\n"
    compare(EVALS / "mocks" / "acuandata" / "_tools.json", text, request.config.getoption("--record"))


def test_every_folder_of_answers_belongs_to_a_case() -> None:
    folders = {file.parent.parent.parent.name for file in EVALS.glob("*/mocks/acuandata/*.md")}
    assert folders == set(ANSWERS) - {"."}
    assert all((EVALS / case / "prompt.md").is_file() for case in folders)

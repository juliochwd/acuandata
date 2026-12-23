"""Every tool through the protocol, with the client of the official SDK, on recorded answers."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest

mcp = pytest.importorskip("mcp", reason="the official SDK, used here as a client, is not installed")

ROOT = Path(__file__).parent.parent
PLUGIN = ROOT / "plugins" / "acuandata"
POVERTY = "var:3500:497"


def ask(folder: Path, calls: list[tuple[str, dict[str, Any]]], mode: str = "auto") -> list[Any]:
    """Results of the calls, made one after the other in one connection."""
    paths = [PLUGIN, PLUGIN / "skills" / "riset-bps" / "scripts", ROOT / "tests"]
    server = mcp.StdioServerParameters(
        command=sys.executable,
        args=[str(ROOT / "tests" / "replay_server.py")],
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join(map(str, paths)),
            "BPS_API_KEY": "testkey0testkey0",
            "ACUANDATA_OUTPUT_DIR": str(folder),
        },
    )

    async def talk() -> list[Any]:
        async with mcp.Client(server, mode=mode, read_timeout_seconds=60) as client:
            return [await client.call_tool(name, arguments) for name, arguments in calls]

    return asyncio.run(talk())


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_every_tool_answers_with_text_and_structured_content(tmp_path: Path, mode: str) -> None:
    calls: list[tuple[str, dict[str, Any]]] = [
        ("bps_search", {"query": "persentase penduduk miskin", "region": "Jatim"}),
        ("bps_browse", {"topic": "census"}),
        ("bps_lookup", {"kind": "region", "text": "Kota Malang"}),
        ("bps_describe", {"ref": POVERTY}),
        ("bps_get_data", {"ref": POVERTY, "rows": ["Jawa Timur"], "start_year": 2024}),
        ("bps_get_trade", {"flow": "export", "hs_codes": ["09"], "start_year": 2024, "end_year": 2024}),
        ("bps_get_document", {"ref": "pub:3500:2b537a8d85b42cfcbc4acb0c"}),
        ("bps_save_dataset", {"ref": POVERTY, "file_name": "miskin", "start_year": 2024}),
    ]
    for (name, _), result in zip(calls, ask(tmp_path, calls, mode)):
        assert not result.is_error, (name, result.content[0].text)
        assert json.loads(result.content[0].text) == result.structured_content, name
    assert {file.name for file in tmp_path.iterdir()} == {
        f"miskin.{kind}" for kind in ("csv", "xlsx", "ris", "source.json")
    }


def test_mistakes_are_explained_without_jargon(tmp_path: Path) -> None:
    calls: list[tuple[str, dict[str, Any]]] = [
        ("bps_get_data", {"ref": POVERTY, "year": 2024}),
        ("bps_get_trade", {"flow": "both", "hs_codes": []}),
        ("bps_get_data", {"ref": POVERTY, "rows": ["Atlantis"]}),
    ]
    unknown, wrong, missing = ask(tmp_path, calls)
    assert all(result.is_error for result in (unknown, wrong, missing))
    assert "year is not an argument of this tool" in unknown.content[0].text
    assert "flow must be one of: export, import. hs_codes must have at least 1" in wrong.content[0].text
    assert "This table has no row 'Atlantis'" in missing.content[0].text
    assert "pydantic" not in "".join(result.content[0].text for result in (unknown, wrong, missing))

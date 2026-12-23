from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from typing import Any

import mcp
import pytest

from acuandata_library import cli, publications, server
from conftest import IMPRINT, FakeEmbedder, Make, pdf

CITATION = "BPS. (2024). Keadaan Angkatan Kerja. https://www.bps.go.id/id/publication/x.html"


def talk(calls: list[tuple[str, dict[str, Any]]]) -> list[Any]:
    async def run() -> list[Any]:
        async with mcp.Client(server.mcp) as client:
            return [await client.call_tool(name, arguments) for name, arguments in calls]

    return asyncio.run(run())


def test_a_publication_can_be_added_found_and_removed(make: Make, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(server, "_library", make(FakeEmbedder()))
    text = pdf([["Referensi waktu survei adalah seminggu yang lalu."]])
    monkeypatch.setattr(publications, "fetch", lambda url, target: target.write_bytes(text))
    link = "https://webapi.bps.go.id/download.php?f=TOKEN"
    added, found, status, removed, gone = talk(
        [
            (
                "bps_add_publication",
                {"download_url": link, "title": "Angkatan Kerja", "citation": CITATION},
            ),
            (
                "bps_search_library",
                {"question": "referensi waktu survei", "keywords": ["seminggu yang lalu"]},
            ),
            ("bps_library_status", {}),
            ("bps_remove_publication", {"title": "Angkatan Kerja"}),
            ("bps_remove_publication", {"title": "Angkatan Kerja"}),
        ]
    )
    assert added.structured_content["pages_with_text"] == 1
    first = found.structured_content["passages"][0]
    assert (first["document"], first["page"], first["sources"]) == ("Angkatan Kerja", 1, [CITATION])
    assert status.structured_content["publications"] == ["Angkatan Kerja"]
    assert not removed.is_error
    assert gone.is_error and "no publication" in gone.content[0].text


def test_an_assistant_cannot_add_a_file_of_the_user(
    make: Make, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Not even a manuscript that quotes BPS so well that it looks like a publication."""
    library = make(FakeEmbedder())
    monkeypatch.setattr(server, "_library", library)
    file = tmp_path / "skripsi.pdf"
    file.write_bytes(pdf([[*IMPRINT, "Naskah skripsi."]]))
    for address in (str(file), file.as_uri(), "https://example.com/skripsi.pdf"):
        (refused,) = talk(
            [("bps_add_publication", {"download_url": address, "title": "Skripsi", "citation": CITATION})]
        )
        assert refused.is_error and "Only the user can add a file" in refused.content[0].text
    assert library.status()["publications"] == []


@pytest.mark.parametrize("answer", [None, "", "no", "yes"])
def test_the_command_line_asks_before_it_adds_a_file(
    answer: str | None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    file = tmp_path / "sakernas.pdf"
    file.write_bytes(pdf([[*IMPRINT, "Referensi waktu survei adalah seminggu yang lalu."]]))
    monkeypatch.setattr("sys.stdin.isatty", lambda: answer is not None, raising=False)
    monkeypatch.setattr("builtins.input", lambda _: answer)
    code = cli.main(["add", str(file), "--title", "Angkatan Kerja", "--citation", CITATION])
    shown = capsys.readouterr()
    assert code == (0 if answer == "yes" else 1)
    if answer == "yes":
        assert '"Angkatan Kerja"' in shown.out
    if answer is None:
        assert "only after you agree" in shown.err
    else:
        assert "sent to OpenRouter and NVIDIA" in shown.err


def test_tools_describe_themselves() -> None:
    async def run() -> list[Any]:
        async with mcp.Client(server.mcp) as client:
            return (await client.list_tools()).tools

    tools = {tool.name: tool for tool in asyncio.run(run())}
    assert set(tools) == {
        "bps_search_library",
        "bps_add_publication",
        "bps_remove_publication",
        "bps_library_status",
    }
    for tool in tools.values():
        assert tool.description and tool.output_schema and tool.annotations.title
    assert tools["bps_search_library"].annotations.read_only_hint
    assert tools["bps_remove_publication"].annotations.destructive_hint
    assert tools["bps_search_library"].input_schema["required"] == ["question", "keywords"]


def test_the_server_starts_without_model_key_or_network(knowledge: Path, tmp_path: Path) -> None:
    """The real program over standard input and output, where a stray print would break the protocol."""
    environment = {
        **os.environ,
        "ACUANDATA_KNOWLEDGE": str(knowledge),
        "HTTPS_PROXY": "http://127.0.0.1:9",  # Nothing listens there.
        "https_proxy": "http://127.0.0.1:9",
        "NO_PROXY": "",
        "no_proxy": "",
        "OPENROUTER_API_KEY": "sk-or-v1-not-a-real-key",
        "ACUANDATA_LIBRARY_MODELS": "nemotron",
    }
    program = mcp.StdioServerParameters(
        command=sys.executable, args=["-m", "acuandata_library.cli", "serve"], env=environment
    )

    async def run() -> Any:
        async with mcp.Client(program, read_timeout_seconds=60) as client:
            return await client.call_tool(
                "bps_search_library", {"question": "batas miskin", "keywords": ["GK"]}
            )

    result = asyncio.run(run())
    assert not result.is_error
    assert result.structured_content["method"] == "keywords"
    assert result.structured_content["passages"][0]["section"] == "Kemiskinan > Garis Kemiskinan"
    warnings = " ".join(result.structured_content["warnings"])
    assert "OpenRouter cannot be reached" in warnings and "could not be downloaded" in warnings
    assert "not-a-real-key" not in str(result)


def test_the_command_line_reports_problems(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["remove", "Tidak Ada"]) == 1
    assert "no publication" in capsys.readouterr().err
    assert cli.main(["status"]) == 0
    assert '"publications": []' in capsys.readouterr().out

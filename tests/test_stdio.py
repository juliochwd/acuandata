"""The protocol layer: the command of the plugin, both eras of MCP, and messages that break the rules."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from mcp_stdio import Server, Tool, ToolFailure, cancelled

PLUGIN = Path(__file__).parent.parent / "plugins" / "acuandata"
VERSION = "io.modelcontextprotocol/protocolVersion"
MODERN = {VERSION: "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {}}
OPEN = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}
HALF = "\ud800"  # Half of a character, which JSON can write but UTF-8 cannot.
waiting = threading.Event()
stopped = threading.Event()


def echo(text: str = "") -> dict[str, Any]:
    if text == "crash":
        raise KeyError("secret detail")
    if text == "fail":
        raise ToolFailure("Try something else.")
    if text == "wait":
        waiting.wait(5)
    if text == "until cancelled":
        for _ in range(500):
            if cancelled():
                stopped.set()
                break
            time.sleep(0.01)
    print("stray output")
    return {"text": text}


SCHEMA = {"type": "object", "properties": {"text": {"type": "string"}}}
SERVER = ("test", "Test", "1.0", "Read this.", [Tool("echo", "Echo", "Repeats.", SCHEMA, SCHEMA, echo)])


def talk(*messages: dict[str, Any] | str, expect: int) -> dict[Any, dict[str, Any]]:
    """Answers by request id."""
    output = io.BytesIO()

    def lines() -> Iterator[bytes]:
        for message in messages:
            text = message if isinstance(message, str) else json.dumps({"jsonrpc": "2.0", **message})
            yield text.encode() + b"\n"
        deadline = time.monotonic() + 5
        while output.getvalue().count(b"\n") < expect and time.monotonic() < deadline:
            time.sleep(0.005)

    Server(*SERVER).run(lines(), output)  # type: ignore[arg-type]
    answers = [json.loads(line) for line in output.getvalue().splitlines()]
    assert len(answers) == expect
    return {answer["id"]: answer for answer in answers}


def call(number: Any, text: str, **more: Any) -> dict[str, Any]:
    params = {"name": "echo", "arguments": {"text": text}, **more}
    return {"id": number, "method": "tools/call", "params": params}


def test_current_clients_send_their_version_with_every_request() -> None:
    meta = {"_meta": MODERN}
    answers = talk(
        {"id": 1, "method": "server/discover", "params": meta},
        {"id": "b", "method": "tools/list", "params": meta},
        call(3, "hai", **meta),
        expect=3,
    )
    discovered = answers[1]["result"]
    assert discovered["supportedVersions"] == ["2026-07-28"]
    assert discovered["capabilities"] == {"tools": {}}
    assert discovered["instructions"] == "Read this."
    listed = answers["b"]["result"]
    assert [tool["name"] for tool in listed["tools"]] == ["echo"]
    called = answers[3]["result"]
    assert called["structuredContent"] == {"text": "hai"} == json.loads(called["content"][0]["text"])
    for result in (discovered, listed, called):
        assert result["resultType"] == "complete"
        assert result["_meta"]["io.modelcontextprotocol/serverInfo"]["name"] == "test"
    for result in (discovered, listed):
        assert result["ttlMs"] > 0


@pytest.mark.parametrize(("asked", "given"), [("2025-06-18", "2025-06-18"), ("1999-01-01", "2025-11-25")])
def test_older_clients_initialize_first(asked: str, given: str) -> None:
    answers = talk(
        {"id": 1, "method": "initialize", "params": {**OPEN, "protocolVersion": asked}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "ping"},
        {"id": 3, "method": "tools/list"},
        call(4, "hai"),
        expect=4,
    )
    assert answers[1]["result"]["protocolVersion"] == given
    assert answers[1]["result"]["serverInfo"] == {"name": "test", "title": "Test", "version": "1.0"}
    assert answers[2]["result"] == {}
    assert set(answers[3]["result"]) == {"tools"}
    assert answers[4]["result"]["structuredContent"] == {"text": "hai"}


def test_broken_requests_get_the_error_of_the_specification() -> None:
    old = {VERSION: "1900-01-01", "io.modelcontextprotocol/clientCapabilities": {}}
    meta = {"_meta": MODERN}
    answers = talk(
        "{not json",
        "[]",
        {"id": None, "method": "tools/list"},
        {"id": 1, "result": {}},
        {"id": 2, "method": "tools/list"},
        {"id": 3, "method": "tools/list", "params": {"_meta": old}},
        {"id": 4, "method": "tools/list", "params": {"_meta": {VERSION: "2026-07-28"}}},
        {"id": 5, "method": "resources/list", "params": meta},
        {"id": 6, "method": "tools/call", "params": {**meta, "name": "nope"}},
        {"id": 7, "method": "tools/call", "params": {**meta, "name": "echo", "arguments": [1]}},
        expect=6,
    )
    codes = {number: answer["error"]["code"] for number, answer in answers.items()}
    assert codes == {2: -32602, 3: -32022, 4: -32602, 5: -32601, 6: -32602, 7: -32602}
    assert answers[3]["error"]["data"] == {"supported": ["2026-07-28"], "requested": "1900-01-01"}


@pytest.mark.parametrize(
    "message",
    [
        "[" * 200_000,
        '{"jsonrpc":"2.0","id":9,"method":"tools/list","params":' + '{"a":' * 200_000,
        "\ud83d".encode("utf-8", "surrogatepass").decode("latin-1"),
        {"method": "notifications/cancelled", "params": {"requestId": [1]}},
        {"method": "notifications/cancelled", "params": {"requestId": {"a": 1}}},
        {"method": "notifications/cancelled", "params": [1]},
        {"method": "notifications/cancelled"},
        {"id": [1], "method": "tools/list"},
        {"id": 1.5, "method": "tools/list"},
    ],
)
def test_no_message_stops_the_server(message: dict[str, Any] | str) -> None:
    answers = talk(message, {"id": 1, "method": "ping"}, call(2, "hai", _meta=MODERN), expect=2)
    assert answers[1]["result"] == {}
    assert answers[2]["result"]["structuredContent"] == {"text": "hai"}


def test_half_characters_are_answered() -> None:
    meta = {"_meta": MODERN}
    answers = talk(
        {"id": HALF, "method": "tools/list", "params": meta},
        {"id": 1, "method": "tools/call", "params": {**meta, "name": HALF}},
        {"id": 2, "method": "tools/list", "params": {"_meta": {**MODERN, VERSION: [HALF]}}},
        {"id": 3, "method": HALF, "params": meta},
        call(4, HALF, **meta),
        expect=5,
    )
    assert answers[HALF]["result"]["tools"]
    assert [answers[number]["error"]["code"] for number in (1, 2, 3)] == [-32602, -32602, -32601]
    assert answers[4]["result"]["structuredContent"] == {"text": HALF}


def test_failures_of_tools_are_results_and_crashes_hide_their_details(
    capsys: pytest.CaptureFixture[str],
) -> None:
    meta = {"_meta": MODERN}
    answers = talk(call(1, "fail", **meta), call(2, "crash", **meta), call(3, "x", **meta), expect=3)
    assert answers[1]["result"]["isError"]
    assert answers[1]["result"]["content"][0]["text"] == "Try something else."
    assert answers[2]["result"]["isError"]
    assert "KeyError" in answers[2]["result"]["content"][0]["text"]
    assert not answers[3]["result"]["isError"]
    seen = capsys.readouterr()
    assert "secret detail" not in json.dumps(answers) + seen.err


def test_a_slow_tool_holds_nothing_up_and_can_be_cancelled() -> None:
    meta = {"_meta": MODERN}
    waiting.clear()
    try:
        answers = talk(
            call(1, "wait", **meta),
            {"method": "notifications/cancelled", "params": {"requestId": 1}},
            {"id": 2, "method": "tools/list", "params": meta},
            call(3, "quick", **meta),
            expect=2,
        )
    finally:
        waiting.set()
    assert set(answers) == {2, 3}


def test_a_cancelled_tool_learns_of_it() -> None:
    stopped.clear()
    cancel = {"method": "notifications/cancelled", "params": {"requestId": 1}}
    talk(call(1, "until cancelled", _meta=MODERN), cancel, {"id": 2, "method": "ping"}, expect=1)
    assert stopped.wait(5)


def test_the_plugin_command_starts_a_server_that_explains_a_missing_key(tmp_path: Path) -> None:
    entry = json.loads((PLUGIN / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["acuandata"]
    assert entry["command"] == "python3"
    arguments = [arg.replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN)) for arg in entry["args"]]
    unset = {"BPS_API_KEY": "${user_config.bps_api_key}", "XDG_CONFIG_HOME": str(tmp_path)}
    process = subprocess.Popen(  # noqa: S603
        [sys.executable, *arguments],
        env={**os.environ, **unset, "ACUANDATA_CACHE": "off"},
        cwd=tmp_path,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert process.stdin and process.stdout and process.stderr
    params = {"_meta": MODERN, "name": "bps_search", "arguments": {"query": "kemiskinan"}}
    request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}
    process.stdin.write(json.dumps(request).encode() + b"\n")
    process.stdin.flush()
    answer = json.loads(process.stdout.readline())
    assert "No BPS API key is configured" in answer["result"]["content"][0]["text"]
    process.stdin.close()
    assert process.wait(10) == 0
    assert process.stderr.read() == b""
    process.stdout.close()
    process.stderr.close()

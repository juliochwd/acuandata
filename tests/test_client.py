"""The network layer: limits, retries, failures, cache, and above all that the key never leaks."""

from __future__ import annotations

import http.client
import io
import json
import os
import threading
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

import bps
from bps_core import client as network
from bps_core import export, settings
from bps_core.client import BpsClient
from bps_core.dynamic import _match
from bps_core.errors import BpsError

KEY = "secretsecretsecret"
Answer = tuple[int, dict[str, str], bytes]


def answer(body: Any, status: int = 200, **headers: str) -> Answer:
    raw = body.encode() if isinstance(body, str) else json.dumps(body).encode()
    return status, {name.replace("_", "-"): value for name, value in headers.items()}, raw


class Script:
    """Gives the prepared answers one after the other."""

    def __init__(self, *answers: Answer | Exception) -> None:
        self.answers = list(answers)
        self.urls: list[str] = []
        self.headers: list[Mapping[str, str]] = []

    def __call__(self, url: str, headers: Mapping[str, str]) -> Answer:
        self.urls.append(url)
        self.headers.append(headers)
        given = self.answers.pop(0)
        if isinstance(given, Exception):
            raise given
        return given


@pytest.fixture(autouse=True)
def key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BPS_API_KEY", KEY)


OK = answer({"status": "OK", "data": [{"page": 1, "pages": 1, "total": 1}, [1]]})


def client(script: Script, waits: list[float] | None = None, **options: Any) -> BpsClient:
    return BpsClient(transport=script, sleep=(waits if waits is not None else []).append, **options)


def test_key_goes_to_bps_and_nowhere_else() -> None:
    script = Script(answer({"status": "OK", "note": f"/key/{KEY}/"}), answer({"data": []}))
    reply = client(script).get("/v1/api/list/model/var", {"page": 2, "keyword": None})
    assert script.urls == [f"https://webapi.bps.go.id/v1/api/list/model/var/key/{KEY}?page=2"]
    assert KEY not in json.dumps([reply.url, reply.data])
    client(script).get("/v1/sdgs/goals")
    assert KEY not in script.urls[1]
    assert script.headers[1]["Token"] == KEY


@pytest.mark.parametrize(
    "failure",
    [
        OSError(f"cannot open https://webapi.bps.go.id/v1/key/{KEY}"),
        http.client.InvalidURL(f"URL can't contain control characters. '/v1/key/{KEY}'"),
        answer(f"<html>{KEY}</html>", 500),
        answer(f"<html>{KEY}</html>", 403),
        answer({"status": "Error", "message": f"{KEY} is wrong"}, 400),
        answer([f"<!DOCTYPE html><html>{KEY}"]),
    ],
)
def test_errors_do_not_show_the_key(failure: Answer | Exception) -> None:
    with pytest.raises(BpsError) as caught:
        client(Script(failure, failure, failure)).get("/v1/api/x")
    assert KEY not in str(caught.value)
    assert caught.value.__cause__ is None


def test_temporary_failures_are_retried_with_growing_pauses() -> None:
    waits: list[float] = []
    script = Script(OSError("reset"), answer("", 503), OK)
    assert client(script, waits).page("/v1/api/x").items == [1]
    assert waits == [1.0, 2.0]


def test_rate_limit_follows_retry_after_and_gives_up_on_long_waits() -> None:
    waits: list[float] = []
    client(Script(answer("", 429, retry_after="7"), OK), waits).get("/v1/api/x")
    assert waits == [7.0]
    script = Script(answer("", 429, retry_after="3600"))
    with pytest.raises(BpsError, match="Wait 3600 seconds") as caught:
        client(script).get("/v1/api/x")
    assert caught.value.kind == "rate_limit"
    assert len(script.urls) == 1


def test_requests_slow_down_before_the_limit_is_reached() -> None:
    waits: list[float] = []
    low = (OK[0], {"ratelimit-remaining": "1"}, OK[2])
    slow = client(Script(low, OK, OK), waits)
    for number in range(3):
        slow.get(f"/v1/api/{number}")
    assert waits == [4.0]


def test_a_burst_waits_for_the_minute_to_pass() -> None:
    waits: list[float] = []
    burst = client(Script(*[OK] * 51), waits, now=lambda: 1000.0)
    for number in range(51):
        burst.get(f"/v1/api/{number}")
    assert waits == [60.0]


@pytest.mark.parametrize(
    ("given", "kind"),
    [
        (answer({"status": "Error", "message": "Invalid API KEY"}), "auth"),
        (answer({"status": "Error", "code": "KEY_MISSING", "message": "?"}, 401), "auth"),
        (answer({"errors": [{"title": "Unauthorized", "detail": "no"}]}, 401), "auth"),
        (answer({"status": "Error", "message": "tahun tidak valid"}, 400), "invalid_request"),
        (answer({"status": "Error", "data": None}, 404), "not_found"),
        (answer("<html>", 200), "blocked"),
        (answer(["<!DOCTYPE html><html>"]), "blocked"),
        (answer("[1, 2]"), "unexpected"),
        (answer("[" * 200_000), "blocked"),
        (answer("", 500), "unavailable"),
    ],
)
def test_every_way_bps_reports_a_failure(given: Answer, kind: str) -> None:
    with pytest.raises(BpsError) as caught:
        client(Script(given, given, given)).get("/v1/api/x")
    assert caught.value.kind == kind
    assert caught.value.hint


def test_half_characters_of_bps_can_be_shown_and_saved() -> None:
    body = r'{"status": "OK", "title": "a\ud800b\udc00c \ud83d\ude00", "other": "\uD83D"}'
    data = client(Script(answer(body))).get("/v1/api/x").data
    assert data["title"] == "a\ufffdb\ufffdc \U0001f600"
    assert data["other"] == "\ufffd"
    json.dumps(data, ensure_ascii=False).encode("utf-8")


def test_a_cancelled_request_asks_bps_nothing_more() -> None:
    cancelled = threading.Event()
    script = Script(OK, OK)
    stopping = client(script, stopped=cancelled.is_set)
    stopping.get("/v1/api/1")
    cancelled.set()
    with pytest.raises(BpsError, match="cancelled"):
        stopping.get("/v1/api/2")
    assert len(script.urls) == 1


def test_lists_are_read_to_the_last_page() -> None:
    pages = [
        answer({"status": "OK", "data": [{"page": n, "pages": 3, "total": 5}, items]})
        for n, items in ((1, [1, 2]), (2, [3, 4]), (3, [5]))
    ]
    script = Script(*pages)
    whole = client(script).pages("/v1/api/x")
    assert whole.items == [1, 2, 3, 4, 5]
    assert [url.rpartition("?")[2] for url in script.urls[1:]] == ["page=2", "page=3"]


def test_unavailable_lists_are_empty() -> None:
    given = answer({"status": "OK", "data-availability": "list-not-available", "data": ""})
    page = client(Script(given)).page("/v1/api/x")
    assert (page.items, page.pages, page.total) == ([], 0, 0)


def test_cache_keeps_the_date_of_the_real_answer_and_no_key(tmp_path: Path) -> None:
    clock = [1000.0]
    script = Script(OK, OK)
    cached = client(script, cache_dir=tmp_path / "cache", now=lambda: clock[0])
    first = cached.get("/v1/api/x", ttl=60)
    clock[0] = 1050.0
    second = cached.get("/v1/api/x", ttl=60)
    assert (first.from_cache, second.from_cache) == (False, True)
    assert second.fetched_at == 1000.0
    clock[0] = 1061.0
    assert not cached.get("/v1/api/x", ttl=60).from_cache
    files = list((tmp_path / "cache").iterdir())
    assert len(files) == 1
    assert KEY not in files[0].read_text() + files[0].name
    if os.name == "posix":
        assert files[0].stat().st_mode & 0o077 == 0


def test_failures_are_not_cached(tmp_path: Path) -> None:
    script = Script(answer({"status": "Error", "message": "x"}, 400), OK)
    cached = client(script, cache_dir=tmp_path)
    with pytest.raises(BpsError):
        cached.get("/v1/api/x")
    assert not cached.get("/v1/api/x").from_cache


def test_missing_and_malformed_keys(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    for value in ("", "${user_config.bps_api_key}"):
        monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_BPS_API_KEY", value)
        monkeypatch.setenv("BPS_API_KEY", value)
        with pytest.raises(BpsError, match=r"webapi\.bps\.go\.id/developer"):
            client(Script()).get("/v1/api/x")
    monkeypatch.setenv("BPS_API_KEY", "abc def")
    with pytest.raises(BpsError) as caught:
        client(Script()).get("/v1/api/x")
    assert "abc def" not in str(caught.value)
    monkeypatch.delenv("BPS_API_KEY")
    settings.key_file().parent.mkdir()
    settings.key_file().write_text("filekey\n")
    assert settings.load_key() == "filekey"


def test_the_plugin_setting_comes_before_the_environment_and_the_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    settings.save_key("filekey")
    monkeypatch.setenv("BPS_API_KEY", "environmentkey")
    monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_BPS_API_KEY", "settingkey")
    assert settings.load_key() == "settingkey"
    # A setting left empty must not hide the key that Codex, OpenCode, Pi or Claude Desktop hand over.
    for empty in ("", "${user_config.bps_api_key}"):
        monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_BPS_API_KEY", empty)
        assert settings.load_key() == "environmentkey"
    monkeypatch.delenv("BPS_API_KEY")
    assert settings.load_key() == "filekey"


def test_an_agent_can_ask_for_the_key_without_seeing_it(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.delenv("BPS_API_KEY")
    monkeypatch.setattr("sys.stdin", io.StringIO("a key sent by the agent is not read"))
    monkeypatch.setattr("sys.argv", ["bps.py", "set-key"])
    script = Script()
    monkeypatch.setattr(
        bps, "BpsClient", lambda **options: BpsClient(transport=script, sleep=lambda _: None, **options)
    )
    good, bad, down = (
        OK,
        answer({"status": "Error", "message": "Invalid API Key"}, 401),
        answer("<html>", 503),
    )
    path = settings.key_file()
    steps: tuple[tuple[str, Answer, str, str], ...] = (
        ("", good, "nothing was saved", "missing"),
        ("cutoff", bad, "rejected", "missing"),
        ("untested", down, "not known", "untested"),
        (KEY, good, '"accepted_by_bps":"yes"', KEY),
        ("cutoff", bad, "rejected", KEY),
        ("untested", down, "stored before was kept", KEY),
    )
    for typed, reply, said, stored in steps:
        script.answers = [reply] * 9
        monkeypatch.setattr(bps, "_typed_key", lambda typed=typed: typed + "\n")
        assert bps.main() == (0 if stored == typed else 1)
        shown = "".join(capsys.readouterr())
        assert said in shown
        assert not typed or typed not in shown
        assert (path.read_text().strip() if path.is_file() else "missing") == stored


def test_without_a_window_the_person_is_sent_to_a_terminal(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def forbidden(*_: object, **__: object) -> None:
        raise PermissionError("Operation not permitted")

    # On Windows empty input says that it is a terminal, so only the output tells an agent from a person.
    terminal = io.StringIO()
    monkeypatch.setattr(terminal, "isatty", lambda: True, raising=False)
    monkeypatch.setattr("sys.stdin", terminal)
    monkeypatch.setattr("sys.platform", "darwin")
    monkeypatch.setattr("subprocess.run", forbidden)
    monkeypatch.setattr("sys.argv", ["bps.py", "set-key"])
    assert bps.main() == 1
    error = json.loads(capsys.readouterr().err)
    assert "own terminal" in error["message"]
    assert "set-key" in error["message"]


def test_a_folder_that_cannot_be_written_is_reported_before_the_key_is_typed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "file").write_text("")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "file"))
    monkeypatch.setattr(bps, "_typed_key", lambda: pytest.fail("asked for the key"))
    monkeypatch.setattr("sys.argv", ["bps.py", "set-key"])
    assert bps.main() == 1
    assert "not saved" in json.loads(capsys.readouterr().err)["message"]


def test_a_saved_key_is_private_and_replaces_the_old_one(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.delenv("BPS_API_KEY")
    settings.save_key("first")
    path = settings.save_key(" second\n")
    assert settings.load_key() == "second"
    if os.name == "posix":
        assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(BpsError, match="characters"):
        settings.save_key("not a key")
    assert settings.load_key() == "second"


def test_values_with_an_ambiguous_key_are_withheld() -> None:
    # Row 1 with category 23 and row 12 with category 3 both give the key 1 | 7 | 23... only if joined badly;
    # here row "1" + variable "11" + category "1" equals row "11" + variable "11" + category "".
    rows = {"1": "A", "11": "B"}
    categories = {"11": "x", "1": "y"}
    values, warnings = _match("1", rows, categories, {"126": "2026"}, {"0": "Tahun"}, {"11111260": 5, "9": 1})
    shared = [value for value in values if (value.row, value.category) in {("1", "11"), ("11", "1")}]
    assert [value.value for value in shared] == [None, None]
    assert any("more than one row" in warning for warning in warnings)
    assert any("matches none of the labels" in warning for warning in warnings)


@contextmanager
def web_server(status: int, location: str = "") -> Iterator[tuple[str, list[str]]]:
    """A local address, and the requests it receives as text."""
    seen: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            seen.append(f"{self.path} {self.headers}")
            self.send_response(status)
            if location:
                self.send_header("Location", location)
            self.end_headers()

        def log_message(self, *_: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", seen
    finally:
        server.shutdown()
        server.server_close()


def test_the_key_does_not_follow_a_redirect_to_another_host(monkeypatch: pytest.MonkeyPatch) -> None:
    with web_server(200) as (stranger, received), web_server(302, f"{stranger}/{KEY}") as (bps, asked):
        monkeypatch.setattr(network, "HOST", bps)
        with pytest.raises(BpsError) as caught:
            BpsClient().get("/v1/sdgs/goals")
    assert KEY in asked[0]
    assert received == []
    assert KEY not in str(caught.value)


@pytest.mark.parametrize(
    "address",
    [
        "https://webapi.bps.go.id.example.org/v1",
        "https://webapi.bps.go.id@example.org/v1",
        "https://webapi.bps.go.id:443@example.org/v1",
        "http://webapi.bps.go.id/v1",
        "https://www.bps.go.id/v1",
    ],
)
def test_only_the_bps_host_is_contacted(address: str) -> None:
    with pytest.raises(ValueError, match="Only the BPS"):
        network.http_get(address, {})


@pytest.mark.parametrize("folder", [".ssh", ".claude/skills", "Documents/.hidden", "../elsewhere", "/etc"])
def test_datasets_stay_in_ordinary_folders(
    folder: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ACUANDATA_OUTPUT_DIR", str(tmp_path))
    with pytest.raises(BpsError) as caught:
        export.output_folder(folder)
    assert caught.value.kind == "invalid_folder"
    assert export.output_folder("riset/data") == (tmp_path / "riset" / "data").resolve()

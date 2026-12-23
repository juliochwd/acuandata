"""Tests run on recorded answers of the WebAPI. `pytest --record` asks BPS for the ones that are missing."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from bps_core import settings
from bps_core.client import HOST, BpsClient, http_get
from bps_core.service import Service

FIXTURES = Path(__file__).parent / "fixtures"
TEST_KEY = "testkey0testkey0testkey0testkey0"
# 2026-12-23 12:00 WIB, so that access dates in expected results never change.
NOW = 1798002000.0


class Replay:
    """Answers from files. The file name is the request without key, so a changed request is noticed."""

    def __init__(self, record: bool) -> None:
        self.record = record
        self.requests: list[str] = []

    def __call__(self, url: str, headers: Mapping[str, str]) -> tuple[int, Mapping[str, str], bytes]:
        key = headers.get("Token") or re.search(r"/key/([^/?]+)", url).group(1)  # type: ignore[union-attr]
        request = url.replace(HOST, "").replace(f"/key/{key}", "")
        self.requests.append(request)
        file = FIXTURES / (re.sub(r"[^\w.=,-]+", "_", request).strip("_")[:180] + ".json")
        if not file.is_file():
            if not self.record:
                pytest.fail(f"No recorded answer for {request}. Run: pytest --record")
            status, _, body = http_get(url, headers)
            text = body.decode("utf-8", "replace").replace(key, "KEY")
            # Download links carry a private token that differs on every request.
            text = re.sub(r"((?:download|cover)\.php\?f=)[^\"&\\]+", r"\1TOKEN", text)
            try:
                content: Any = json.loads(text)
            except ValueError:
                content = text
            stored = {"request": request, "status": status, "body": content}
            file.write_text(json.dumps(stored, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        answer = json.loads(file.read_text(encoding="utf-8"))
        content = answer["body"]
        return answer["status"], {}, (content if isinstance(content, str) else json.dumps(content)).encode()


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--record", action="store_true", help="record missing answers from the real WebAPI")


@pytest.fixture
def replay(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> Replay:
    record = bool(request.config.getoption("--record"))
    if not record:
        monkeypatch.setenv(settings.KEY_VARIABLE, TEST_KEY)
    return Replay(record)


@pytest.fixture
def service(replay: Replay) -> Service:
    return Service(BpsClient(transport=replay, now=lambda: NOW, sleep=lambda _: None))

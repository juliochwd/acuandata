from __future__ import annotations

import json
import logging
import math
import urllib.request
from collections.abc import Callable
from email.message import Message
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from acuandata_library import net, openrouter
from acuandata_library.errors import LibraryError, ServiceError
from acuandata_library.openrouter import DIMENSION, EMBED_MODEL, RERANK_MODEL, NemotronEmbedder, OpenRouter

KEY = "sk-or-v1-not-a-real-key"
DEGRADED = {
    "error": {"message": "HTTP 400: Function id 'x': DEGRADED function cannot be invoked", "code": 400}
}


class Service:
    """Plays OpenRouter. `answers` are used first, then every request succeeds."""

    def __init__(self, *answers: Any) -> None:
        self.answers = list(answers)
        self.requests: list[dict[str, Any]] = []
        self.addresses: list[str] = []
        self.timeouts: list[float] = []
        self.now = 1_000_000.0
        self.slept: list[float] = []
        self.client = OpenRouter(KEY, transport=self.send, clock=lambda: self.now, sleep=self.sleep)

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds

    def send(self, request: urllib.request.Request, timeout: float) -> tuple[int, Message, bytes]:
        assert request.get_header("Authorization") == f"Bearer {KEY}"
        assert isinstance(request.data, bytes)
        body = json.loads(request.data)
        self.requests.append(body)
        self.addresses.append(request.full_url)
        self.timeouts.append(timeout)
        answer: Any = self.answers.pop(0) if self.answers else (200, {}, None)
        if isinstance(answer, Exception):
            raise answer
        status, fields, content = answer
        headers = Message()
        for name, value in fields.items():
            headers[name] = value
        if content is None:
            content = self.vectors(body) if "input" in body else self.scores(body)
        return status, headers, content if isinstance(content, bytes) else json.dumps(content).encode()

    @staticmethod
    def vectors(body: dict[str, Any]) -> dict[str, Any]:
        rows = []
        for index, text in enumerate(body["input"]):
            row = [0.0] * 4096
            row[len(text)] = 3.0
            row[4095] = 4.0
            rows.append({"index": index, "embedding": row})
        return {"data": rows[::-1], "usage": {"cost": 0}}  # The order is not promised.

    @staticmethod
    def scores(body: dict[str, Any]) -> dict[str, Any]:
        entries = [{"index": i, "relevance_score": len(text)} for i, text in enumerate(body["documents"])]
        return {"results": sorted(entries, key=lambda entry: -entry["relevance_score"])}


def test_vectors_are_shortened_put_in_order_and_scaled() -> None:
    service = Service()
    vectors = NemotronEmbedder(service.client).queries(["a", "bbb"])
    assert vectors.shape == (2, DIMENSION)
    assert vectors.dtype == np.float32
    assert vectors[0, 1] == vectors[1, 3] == pytest.approx(1.0)
    assert service.requests == [{"model": EMBED_MODEL, "input": ["a", "bbb"], "encoding_format": "float"}]
    assert service.addresses == ["https://openrouter.ai/api/v1/embeddings"]


def test_passages_go_out_in_groups() -> None:
    service = Service()
    assert NemotronEmbedder(service.client).passages(["x"] * 150).shape == (150, DIMENSION)
    assert [len(request["input"]) for request in service.requests] == [64, 64, 22]


def test_scores_come_back_in_the_order_of_the_passages() -> None:
    service = Service()
    assert service.client.rerank("q", ["aa", "a", "aaa"]) == [2, 1, 3]
    assert service.requests[0]["model"] == RERANK_MODEL


def test_only_free_models_can_be_called(monkeypatch: pytest.MonkeyPatch) -> None:
    assert EMBED_MODEL.endswith(":free") and RERANK_MODEL.endswith(":free")
    service = Service()
    monkeypatch.setattr(openrouter, "RERANK_MODEL", "nvidia/nemotron-3.5-rerank-8b")
    with pytest.raises(ValueError, match="free"):
        service.client.rerank("q", ["a", "b"])
    assert not service.requests


def test_a_charge_stops_all_further_requests() -> None:
    service = Service((200, {}, {"results": [], "usage": {"cost": 0.001}}))
    with pytest.raises(ServiceError, match="charged"):
        service.client.rerank("q", ["a"])
    service.now += 10 * 86400
    with pytest.raises(ServiceError, match="charged"):
        service.client.embed(["a"], patient=False)
    assert len(service.requests) == 1


@pytest.mark.parametrize(
    "failure",
    [
        TimeoutError(),
        ConnectionResetError(),
        (400, {}, DEGRADED),
        (404, {}, {"error": {"message": "No endpoints found", "code": 404}}),
        (504, {}, b"<html>gateway</html>"),
        (200, {}, {"error": {"message": "upstream", "code": 502}}),
        (200, {}, b"not json"),
        (200, {}, {"results": [{"index": 5, "relevance_score": 1}]}),
        (200, {}, {"results": [{"index": 0, "relevance_score": math.nan}]}),
    ],
)
def test_an_outage_is_reported_once_and_then_left_alone_for_a_while(failure: Any) -> None:
    service = Service(failure)
    for _ in range(3):
        with pytest.raises(ServiceError) as caught:
            service.client.rerank("q", ["a"])
        assert "five minutes" in caught.value.hint
    assert len(service.requests) == 1
    assert max(service.timeouts) <= 15  # A search must not wait for a minute.
    assert service.client.embed(["a"], patient=False).shape == (1, DIMENSION)  # The other model still works.
    service.now += 301
    assert service.client.rerank("q", ["a"]) == [1]


@pytest.mark.parametrize(
    "content",
    [
        {"data": []},
        {"data": [{"index": 0, "embedding": [1.0] * 100}]},
        {"data": [{"index": 0, "embedding": [0.0] * 4096}]},
        {"data": [{"index": 1, "embedding": [1.0] * 4096}]},
        {"data": [{"embedding": "x"}]},
        {},
    ],
)
def test_incomplete_vectors_are_not_used(content: Any) -> None:
    with pytest.raises(ServiceError, match="incomplete"):
        Service((200, {}, content)).client.embed(["a"], patient=False)


def test_the_daily_limit_holds_for_both_models_until_it_ends() -> None:
    service = Service()
    reset = {"X-RateLimit-Reset": str(int((service.now + 7200) * 1000))}
    service.answers = [(429, reset, {"error": {"message": "Rate limit exceeded: free-models-per-day"}})]
    with pytest.raises(ServiceError, match="today are used up") as caught:
        service.client.embed(["a"], patient=True)
    assert "2 hours" in caught.value.hint
    with pytest.raises(ServiceError, match="today are used up"):
        service.client.rerank("q", ["a"])
    assert len(service.requests) == 1
    service.now += 7201
    assert service.client.rerank("q", ["a"]) == [1]


def test_preparing_an_index_waits_for_the_limit_per_minute_but_a_search_does_not() -> None:
    limited: Any = (429, {}, {"error": {"message": "Rate limit exceeded: free-models-per-min"}})
    service = Service(limited)
    assert len(service.client.embed(["a"], patient=True)) == 1
    assert service.slept == [60]
    with pytest.raises(ServiceError, match="too many requests"):
        Service(limited).client.embed(["a"], patient=False)


def test_preparing_an_index_survives_a_short_outage() -> None:
    service = Service((400, {}, DEGRADED), TimeoutError())
    assert len(service.client.embed(["a"], patient=True)) == 1
    assert service.slept == [10, 20]


def test_no_more_than_twenty_requests_leave_per_minute() -> None:
    service = Service()
    service.client.embed(["x"] * 64 * 14, patient=True)
    assert not service.slept
    for _ in range(6):  # Kept free for searches.
        service.client.rerank("q", ["a"])
    with pytest.raises(ServiceError, match="20 free requests"):
        service.client.rerank("q", ["a"])
    assert len(service.requests) == 20
    service.client.embed(["x"], patient=True)
    assert service.slept == [60]


@pytest.mark.parametrize(("status", "words"), [(401, "does not accept the key"), (402, "below zero")])
def test_account_problems_are_explained(status: int, words: str) -> None:
    service = Service((status, {}, {"error": {"message": f"bad key {KEY}"}}))
    with pytest.raises(ServiceError, match=words):
        service.client.embed(["a"], patient=True)
    assert len(service.requests) == 1


def test_the_key_never_shows_up(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    failures = [
        OSError(f"failed for Bearer {KEY}"),
        (401, {}, {"error": KEY}),
        (500, {}, KEY.encode()),
        (200, {}, KEY.encode()),
    ]
    for failure in failures:
        client = Service(failure).client
        with pytest.raises(ServiceError) as caught:
            client.rerank("q", ["a"])
        assert caught.value.__cause__ is None
        assert KEY not in f"{caught.value} {caught.value!r} {client!r}"
    assert KEY not in caplog.text


def test_the_key_is_not_carried_to_another_host() -> None:
    allowed: Callable[[str], bool] = lambda host: host == "openrouter.ai"  # noqa: E731
    for url in ("https://example.org/x", "http://openrouter.ai/x", "https://openrouter.ai@example.org/x"):
        with pytest.raises(net.RefusedAddress):
            net.check(url, allowed)
    handler = next(h for h in vars(net.opener(allowed))["handlers"] if type(h).__name__ == "Redirects")
    request = urllib.request.Request("https://openrouter.ai/api/v1/rerank", headers={"Authorization": KEY})
    with pytest.raises(net.RefusedAddress):
        handler.redirect_request(request, None, 302, "", {}, "https://example.org/")


def test_the_key_comes_from_the_environment_then_from_a_private_file(monkeypatch: pytest.MonkeyPatch) -> None:
    assert openrouter.load_key() is None
    path = openrouter.save_key(f" {KEY}\n")
    assert openrouter.load_key() == KEY
    if Path("/bin/sh").exists():
        assert path.stat().st_mode & 0o777 == 0o600
    monkeypatch.setenv("OPENROUTER_API_KEY", "${user_config.openrouter_api_key}")
    assert openrouter.load_key() == KEY
    monkeypatch.setenv("OPENROUTER_API_KEY", "other")
    assert openrouter.load_key() == "other"
    monkeypatch.setenv("OPENROUTER_API_KEY", "two words")
    with pytest.raises(LibraryError) as caught:
        openrouter.load_key()
    assert "two words" not in str(caught.value)

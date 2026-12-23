"""The free NVIDIA Nemotron models on OpenRouter: an embedding model and a reranker.

A reranker reads a question together with each passage and scores how well they fit, which is more precise
than comparing embeddings, but too slow for a whole library. So it only sorts what the search has found.

The key belongs to the user. It is sent to openrouter.ai only, and never logged or part of an error message.
Only the free variants of the models can be called, so a balance on the account is never spent.
"""

from __future__ import annotations

import http.client
import json
import math
import os
import re
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from collections.abc import Callable, Sequence
from email.message import Message
from pathlib import Path
from typing import Any, TypeVar

import numpy as np

from . import net
from .embedding import Vectors, normalized
from .errors import LibraryError, ServiceError

T = TypeVar("T")
KEY_VARIABLE = "OPENROUTER_API_KEY"
EMBED_MODEL = "nvidia/nemotron-3.5-embed-8b:free"
RERANK_MODEL = "nvidia/nemotron-3.5-rerank-8b:free"
DIMENSION = 1024  # The model gives 4,096 numbers and is made to be cut shorter; this keeps the index small.
_FULL_DIMENSION = 4096
_HOST = "openrouter.ai"
_ADDRESS = f"https://{_HOST}/api/v1/"
_BATCH = 64
_PER_MINUTE = 20  # OpenRouter's limit for free models.
_QUERY_TIMEOUT = 12.0
_PASSAGE_TIMEOUT = 90.0
_MAX_ANSWER = 64 * 1024 * 1024
_OUTAGE_PAUSE = 300.0
_KEY_PAUSE = 3600.0
_EVERY_MODEL = "*"


def key_file() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "acuandata" / "openrouter_api_key"


def load_key() -> str | None:
    """The key from the environment, then from the private key file. None when there is none."""
    key = os.environ.get(KEY_VARIABLE, "").strip()
    # A host that has no value for a setting may pass the placeholder through unchanged.
    if key.startswith("${"):
        key = ""
    path = key_file()
    if not key and path.is_file():
        key = path.read_text(encoding="utf-8").strip()
    return _checked(key) if key else None


def save_key(key: str) -> Path:
    """Write the key to the private key file, readable only by its owner."""
    path = key_file()
    key = _checked(key.strip())
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.unlink(missing_ok=True)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as file:
        file.write(key + "\n")
    return path


def _checked(key: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9._-]+", key):
        raise LibraryError(
            "The OpenRouter key contains characters that keys do not have.",
            "Copy it again from https://openrouter.ai/settings/keys, without quotes or spaces.",
        )
    return key


Transport = Callable[[urllib.request.Request, float], tuple[int, Message, bytes]]


def _send(request: urllib.request.Request, timeout: float) -> tuple[int, Message, bytes]:
    # A redirect to another host would carry the key there, so it is refused.
    opener = net.opener(lambda host: host == _HOST)
    try:
        with opener.open(request, timeout=timeout) as answer:
            return answer.status, answer.headers, answer.read(_MAX_ANSWER + 1)
    except urllib.error.HTTPError as error:
        with error:
            return error.code, error.headers, error.read(65536)


class OpenRouter:
    """Calls the two models. After a failure it rests for a while instead of making every search wait."""

    def __init__(
        self,
        key: str,
        *,
        transport: Transport = _send,
        clock: Callable[[], float] = time.time,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._key = key
        self._transport = transport
        self._clock = clock
        self._sleep = sleep
        self._lock = threading.Lock()
        self._sent: deque[float] = deque()
        self._paused: dict[str, ServiceError] = {}

    def __repr__(self) -> str:
        return "OpenRouter(key=<hidden>)"

    def embed(self, texts: Sequence[str], *, patient: bool) -> Vectors:
        """One row per text. `patient` waits out the limit per minute, for preparing an index."""
        rows = []
        for start in range(0, len(texts), _BATCH):
            part = list(texts[start : start + _BATCH])
            body = {"model": EMBED_MODEL, "input": part, "encoding_format": "float"}
            rows.append(self._call("embeddings", body, _vectors, patient))
        return np.concatenate(rows) if rows else np.zeros((0, DIMENSION), dtype=np.float32)

    def rerank(self, query: str, passages: Sequence[str]) -> list[float]:
        """How well each passage fits the question. Only the order of the scores has a meaning."""
        body = {"model": RERANK_MODEL, "query": query, "documents": list(passages)}
        return self._call("rerank", body, _scores, patient=False)

    # -- one request --------------------------------------------------------------------------------

    def _call(
        self,
        path: str,
        body: dict[str, Any],
        read: Callable[[dict[str, Any], dict[str, Any]], T],
        patient: bool,
    ) -> T:
        model = str(body["model"])
        if not model.endswith(":free"):
            raise ValueError("Only free models may be called.")
        attempts = 4 if patient else 1
        for attempt in range(1, attempts + 1):
            self._check_pause(model)
            self._wait_turn(patient)
            try:
                answer = self._once(path, body, _PASSAGE_TIMEOUT if patient else _QUERY_TIMEOUT)
                try:
                    return read(answer, body)
                except (KeyError, TypeError, ValueError):
                    raise self._broken(model) from None
            except ServiceError as error:
                if attempt == attempts or not error.passing:
                    self._pause(error)
                    raise
                # A limit says when it ends. An outage does not, so the pauses grow.
                pause = 5.0 * 2**attempt if error.model else error.until - self._clock()
                self._sleep(min(max(pause, 1.0), 60.0))
        raise AssertionError("unreachable")

    def _once(self, path: str, body: dict[str, Any], timeout: float) -> dict[str, Any]:
        model = str(body["model"])
        request = urllib.request.Request(  # noqa: S310 - fixed https address
            _ADDRESS + path,
            data=json.dumps(body).encode(),
            headers={
                "Authorization": f"Bearer {self._key}",
                "Content-Type": "application/json",
            },
        )
        try:
            status, headers, content = self._transport(request, timeout)
        except (OSError, http.client.HTTPException) as error:
            # Not `from error`: the exception of the library may carry the request with the key.
            reason = "did not answer in time" if isinstance(error, TimeoutError) else "cannot be reached"
            raise self._outage(model, f"OpenRouter {reason}") from None
        if status != 200:
            raise self._refused(model, status, headers, content)
        try:
            answer = json.loads(content)
        except ValueError:
            raise self._broken(model) from None
        if not isinstance(answer, dict):
            raise self._broken(model)
        if "error" in answer:  # Some failures arrive with status 200.
            raise self._refused(model, _code(answer), headers, content)
        cost = (answer.get("usage") or {}).get("cost") if isinstance(answer.get("usage"), dict) else None
        if isinstance(cost, (int, float)) and cost > 0:
            raise ServiceError(
                f"OpenRouter charged for {model}, which should be free, so it is not used any more.",
                "Check the activity page of your OpenRouter account.",
                until=math.inf,
            )
        return answer

    def _refused(self, model: str, status: int, headers: Message, content: bytes) -> ServiceError:
        detail = content.decode("utf-8", "replace").lower()
        if status in {401, 403}:
            return ServiceError(
                "OpenRouter does not accept the key.",
                f"Create a new one at https://openrouter.ai/settings/keys and store it in {KEY_VARIABLE} or "
                f"in {key_file()}.",
                until=self._clock() + _KEY_PAUSE,
            )
        if status == 402:
            return ServiceError(
                "OpenRouter refuses requests because the balance of the account is below zero.",
                "Free models work again once the balance is not negative.",
                until=self._clock() + _KEY_PAUSE,
            )
        if status == 429:
            until = _reset(headers, self._clock())
            if "per-day" in detail or until - self._clock() > 120:
                hours = max(1, math.ceil((until - self._clock()) / 3600))
                return ServiceError(
                    "The free requests of OpenRouter for today are used up.",
                    f"They return in about {hours} hours.",
                    until=until,
                )
            return ServiceError(
                "OpenRouter is receiving too many requests.",
                "Ask again in a minute.",
                until=until,
                passing=True,
            )
        return self._outage(model, f"The model {model} is out of service at OpenRouter (status {status})")

    def _outage(self, model: str, what: str) -> ServiceError:
        return ServiceError(
            f"{what}.",
            "It is tried again in five minutes.",
            until=self._clock() + _OUTAGE_PAUSE,
            passing=True,
            model=model,
        )

    def _broken(self, model: str) -> ServiceError:
        return ServiceError(
            f"The model {model} gave an incomplete answer, which was not used.",
            "It is tried again in five minutes.",
            until=self._clock() + _OUTAGE_PAUSE,
            model=model,
        )

    # -- limits -------------------------------------------------------------------------------------

    def _check_pause(self, model: str) -> None:
        with self._lock:
            for name in (model, _EVERY_MODEL):
                error = self._paused.get(name)
                if error and self._clock() < error.until:
                    raise error
                self._paused.pop(name, None)

    def _pause(self, error: ServiceError) -> None:
        with self._lock:
            self._paused[error.model or _EVERY_MODEL] = error

    def _wait_turn(self, patient: bool) -> None:
        while True:
            with self._lock:
                now = self._clock()
                while self._sent and now - self._sent[0] >= 60:
                    self._sent.popleft()
                # Preparing an index leaves a few requests per minute for searches.
                if len(self._sent) < (_PER_MINUTE - 6 if patient else _PER_MINUTE):
                    self._sent.append(now)
                    return
                pause = 60 - (now - self._sent[0])
            if not patient:
                raise ServiceError(
                    "OpenRouter allows 20 free requests per minute, and they are used up.",
                    "Ask again in a minute.",
                    until=self._clock() + pause,
                    passing=True,
                )
            self._sleep(pause)


class NemotronEmbedder:
    """Turns texts into vectors with the embedding model at OpenRouter."""

    name = f"{EMBED_MODEL}@{DIMENSION}"
    dimension = DIMENSION

    def __init__(self, service: OpenRouter) -> None:
        self._service = service

    def passages(self, texts: Sequence[str]) -> Vectors:
        return self._service.embed(texts, patient=True)

    def queries(self, texts: Sequence[str]) -> Vectors:
        return self._service.embed(texts, patient=False)


def _vectors(answer: dict[str, Any], body: dict[str, Any]) -> Vectors:
    entries = sorted(answer["data"], key=lambda entry: int(entry["index"]))
    matrix = np.array([entry["embedding"] for entry in entries], dtype=np.float32)
    count = len(body["input"])
    if [entry["index"] for entry in entries] != list(range(count)) or matrix.shape != (
        count,
        _FULL_DIMENSION,
    ):
        raise ValueError
    matrix = matrix[:, :DIMENSION]
    if not np.isfinite(matrix).all() or not matrix.any(axis=1).all():
        raise ValueError
    return normalized(matrix)


def _scores(answer: dict[str, Any], body: dict[str, Any]) -> list[float]:
    scores = {int(entry["index"]): float(entry["relevance_score"]) for entry in answer["results"]}
    if sorted(scores) != list(range(len(body["documents"]))) or not all(map(math.isfinite, scores.values())):
        raise ValueError
    return [scores[index] for index in range(len(scores))]


def _code(answer: dict[str, Any]) -> int:
    error = answer["error"]
    code = error.get("code") if isinstance(error, dict) else None
    return code if isinstance(code, int) else 500


def _reset(headers: Message, now: float) -> float:
    """When a limit ends. OpenRouter names the moment in milliseconds."""
    try:
        until = float(headers.get("X-RateLimit-Reset") or "") / 1000
    except ValueError:
        return now + 60
    return min(max(until, now + 1), now + 86400)

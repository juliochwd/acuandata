"""HTTP access to webapi.bps.go.id: key handling, rate limits, retries, caching and error reading."""

from __future__ import annotations

import contextlib
import hashlib
import http.client
import json
import os
import re
import ssl
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Protocol
from urllib.parse import quote, urlencode

from . import __version__, settings
from .errors import BpsError

HOST = "https://webapi.bps.go.id"
KEY_PLACEHOLDER = "<BPS_API_KEY>"
HOUR = 3600
DAY = 24 * HOUR
_RETRYABLE = {429, 500, 502, 503, 504}
_ATTEMPTS = 3
_MAX_WAIT = 30.0
_PER_MINUTE = 50
# One half of a character that JSON writes as two escapes. Text cut there cannot be passed on or saved.
_HALF_CHARACTER = re.compile(
    r"\\u[dD][89abAB][0-9a-fA-F]{2}(?!\\u[dD][c-fC-F][0-9a-fA-F]{2})"
    r"|(?<!\\u[dD][89abAB][0-9a-fA-F]{2})\\u[dD][c-fC-F][0-9a-fA-F]{2}"
)


@dataclass(frozen=True)
class Reply:
    """One answer from BPS. `url` never holds the key."""

    data: Any
    url: str
    fetched_at: float
    from_cache: bool


@dataclass(frozen=True)
class Page:
    items: list[Any]
    page: int
    pages: int
    total: int
    reply: Reply


class Transport(Protocol):
    def __call__(self, url: str, headers: Mapping[str, str]) -> tuple[int, Mapping[str, str], bytes]: ...


def _ssl_context() -> ssl.SSLContext:
    context = ssl.create_default_context()
    # Some Python builds on macOS ship without certificates; the system bundle fills the gap.
    system = Path("/etc/ssl/cert.pem")
    if not context.cert_store_stats().get("x509_ca") and system.is_file():
        context.load_verify_locations(cafile=str(system))
    return context


class _SameHostOnly(urllib.request.HTTPRedirectHandler):
    """Refuses to follow a redirect to another host, because the request carries the API key."""

    def redirect_request(
        self, req: urllib.request.Request, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> urllib.request.Request | None:
        if not newurl.startswith(HOST + "/"):
            raise BpsError(
                "blocked",
                "BPS redirected the request to another address. It was not followed, to protect the API key.",
                "Try again later. If it keeps happening, report it at the issues page of AcuanData.",
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def http_get(url: str, headers: Mapping[str, str]) -> tuple[int, Mapping[str, str], bytes]:
    if not url.startswith(HOST + "/"):
        raise ValueError("Only the BPS WebAPI host may be contacted.")
    request = urllib.request.Request(url, headers=dict(headers))  # noqa: S310 - host checked above
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=_ssl_context()), _SameHostOnly())
    try:
        with opener.open(request, timeout=45) as answer:
            return answer.status, _lower(answer.headers), answer.read()
    except urllib.error.HTTPError as error:
        with error:
            return error.code, _lower(error.headers), error.read()


def _lower(headers: Any) -> dict[str, str]:
    return {name.lower(): value for name, value in headers.items()} if headers else {}


class BpsClient:
    """Fetches paths of the WebAPI. The key is read when the first request needs it."""

    def __init__(
        self,
        *,
        transport: Transport = http_get,
        cache_dir: Path | None = None,
        now: Callable[[], float] = time.time,
        sleep: Callable[[float], None] = time.sleep,
        stopped: Callable[[], bool] = lambda: False,
        load_key: Callable[[], str] = settings.load_key,
    ) -> None:
        self._transport = transport
        self._cache = cache_dir
        self._now = now
        self._sleep = sleep
        self._stopped = stopped
        self._load_key = load_key
        self._remaining: int | None = None
        self._sent: list[float] = []
        self._lock = threading.Lock()
        self._pruned = False

    # -- public -------------------------------------------------------------------------------------

    def get(self, path: str, query: Mapping[str, object] | None = None, *, ttl: float = HOUR) -> Reply:
        """GET `path` (without the key) and return the decoded, checked JSON.

        Answers are reused for `ttl` seconds, and `fetched_at` keeps the moment BPS really answered.
        """
        params = {name: value for name, value in (query or {}).items() if value not in (None, "")}
        encoded = "?" + urlencode(params) if params else ""
        token_service = path.startswith("/v1/sdgs")
        shown = HOST + path + ("" if token_service else f"/key/{KEY_PLACEHOLDER}") + encoded

        cached = self._read_cache(shown, ttl)
        if cached is not None:
            return cached

        key = self._load_key()
        headers = {"Accept": "application/json", "User-Agent": f"acuandata/{__version__}"}
        if token_service:
            headers["Token"] = key
            url = HOST + path + encoded
        else:
            url = f"{HOST}{path}/key/{key}{encoded}"
        data = self._fetch(url, headers, key)
        reply = Reply(data=data, url=shown, fetched_at=self._now(), from_cache=False)
        self._write_cache(reply)
        return reply

    def page(self, path: str, query: Mapping[str, object] | None = None, *, ttl: float = DAY) -> Page:
        """One page of a list endpoint, whose `data` is `[page information, items]`."""
        reply = self.get(path, query, ttl=ttl)
        data = reply.data.get("data") if isinstance(reply.data, dict) else None
        if not isinstance(data, list) or len(data) < 2 or not isinstance(data[1], list):
            return Page([], 1, 0, 0, reply)
        info = data[0]
        return Page(
            items=data[1],
            page=int(info.get("page") or 1),
            pages=int(info.get("pages") or 1),
            total=int(info.get("total") or len(data[1])),
            reply=reply,
        )

    def pages(
        self, path: str, query: Mapping[str, object] | None = None, *, limit: int = 60, ttl: float = DAY
    ) -> Page:
        """Every page of a list endpoint joined into one. `limit` guards against endless lists."""
        first = self.page(path, query, ttl=ttl)
        items = list(first.items)
        for number in range(2, min(first.pages, limit) + 1):
            items += self.page(path, {**(query or {}), "page": number}, ttl=ttl).items
        return Page(items, 1, 1 if first.pages <= limit else first.pages, first.total, first.reply)

    # -- network ------------------------------------------------------------------------------------

    def _fetch(self, url: str, headers: Mapping[str, str], key: str) -> Any:
        problem = BpsError("unavailable", "BPS did not answer.", "Try again in a few minutes.")
        for attempt in range(_ATTEMPTS):
            self._slow_down()
            if self._stopped():
                raise BpsError("cancelled", "The request was cancelled.", "Ask again if it is still needed.")
            wait = 2.0**attempt
            try:
                status, received, body = self._transport(url, headers)
            except (OSError, http.client.HTTPException) as error:  # Either text can hold the address.
                reason = _redact(str(getattr(error, "reason", error)), key)
                problem = BpsError(
                    "network",
                    f"Could not reach webapi.bps.go.id ({reason}).",
                    "Check the internet connection. A sandbox must allow the host webapi.bps.go.id.",
                )
            else:
                remaining = received.get("ratelimit-remaining", "")
                self._remaining = int(remaining) if remaining.isdigit() else None
                if status not in _RETRYABLE:
                    return _checked(status, _redact(body.decode("utf-8", "replace"), key))
                problem = _temporary(status)
                if status == 429:
                    asked = received.get("retry-after", "")
                    wait = float(asked) if asked.isdigit() else 10.0 * (attempt + 1)
                    if wait > _MAX_WAIT:
                        raise BpsError(
                            "rate_limit",
                            "The BPS request limit for this key is used up.",
                            f"Wait {int(wait)} seconds before asking again. Do not retry sooner.",
                        )
            if attempt < _ATTEMPTS - 1:
                self._sleep(wait)
        raise problem

    def _slow_down(self) -> None:
        """Send at most 50 requests a minute, below the 60 that BPS named in its answers in December 2026."""
        with self._lock:
            now = self._now()
            self._sent = [moment for moment in self._sent if now - moment < 60]
            wait = 0.0
            if len(self._sent) >= _PER_MINUTE:
                wait = 60 - (now - self._sent[-_PER_MINUTE])
            if self._remaining is not None and self._remaining < 5:
                wait = max(wait, 5.0 - self._remaining)
            self._sent.append(now + wait)
        if wait > 0:
            self._sleep(wait)

    # -- cache --------------------------------------------------------------------------------------

    def _cache_file(self, shown: str) -> Path | None:
        if self._cache is None:
            return None
        return self._cache / (hashlib.sha256(shown.encode()).hexdigest()[:40] + ".json")

    def _read_cache(self, shown: str, ttl: float) -> Reply | None:
        path = self._cache_file(shown)
        if path is None or not path.is_file():
            return None
        try:
            stored = json.loads(path.read_text(encoding="utf-8"))
            fetched_at = float(stored["fetched_at"])
            if stored["url"] == shown and 0 <= self._now() - fetched_at < ttl:
                return Reply(stored["data"], shown, fetched_at, True)
        except (OSError, ValueError, KeyError, TypeError):
            return None
        return None

    def _write_cache(self, reply: Reply) -> None:
        path = self._cache_file(reply.url)
        if path is None:
            return
        # A cache that cannot be written only costs speed, so failures are ignored.
        with contextlib.suppress(OSError):
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            self._prune(path.parent)
            temporary = path.with_suffix(f".{os.getpid()}-{threading.get_ident()}.tmp")
            stored = {"url": reply.url, "fetched_at": reply.fetched_at, "data": reply.data}
            temporary.touch(mode=0o600)
            temporary.write_text(json.dumps(stored), encoding="utf-8")
            temporary.replace(path)

    def _prune(self, folder: Path) -> None:
        if self._pruned:
            return
        self._pruned = True
        for file in folder.glob("*.json"):
            if self._now() - file.stat().st_mtime > 7 * DAY:
                file.unlink()


def segment(value: object) -> str:
    """Quote a value for use inside a path."""
    return quote(str(value), safe="=;:,")


def _redact(text: str, key: str) -> str:
    return text.replace(key, KEY_PLACEHOLDER)


def _temporary(status: int) -> BpsError:
    if status == 429:
        return BpsError(
            "rate_limit",
            "The BPS request limit for this key is used up.",
            "Wait a minute, then ask again for less data at once.",
        )
    return BpsError(
        "unavailable",
        f"The BPS service answered with a server error (HTTP {status}).",
        "This is a problem at BPS. Try again later or use another table.",
    )


def _checked(status: int, body: str) -> Any:
    """Decode a body and raise for every way BPS reports a failure, whatever the HTTP status is."""
    try:
        data = json.loads(_HALF_CHARACTER.sub(r"\\ufffd", body))
    except (ValueError, RecursionError):
        raise _blocked(status) from None
    # Some services wrap an HTML error page in a JSON list and still answer 200.
    if isinstance(data, list) and data and isinstance(data[0], str) and "<html" in data[0][:200].lower():
        raise _blocked(status)
    if not isinstance(data, dict):
        raise BpsError("unexpected", "BPS answered in an unknown format.", "Try another table.")

    failed = status >= 400 or str(data.get("status", "OK")).lower() == "error" or "errors" in data
    if not failed:
        return data
    message = _message(data)
    lowered = message.lower()
    rejected = status == 401 or data.get("code") == "KEY_MISSING"
    if rejected or "api key" in lowered or "parameter key" in lowered or "key must be" in lowered:
        raise BpsError(
            "auth",
            "BPS rejected the API key.",
            "Check that the key is copied completely and still active at "
            "https://webapi.bps.go.id/developer/. A new key can take a while to become active.",
        )
    if status == 404 or "tidak ditemukan" in lowered or data.get("data-availability") == "unavailable":
        raise BpsError(
            "not_found",
            "BPS has no record with this reference." + (f" BPS says: {message}" if message else ""),
            "Search again and use a ref returned by the search. Do not build refs by hand.",
        )
    raise BpsError(
        "invalid_request",
        f"BPS refused the request (HTTP {status})." + (f" BPS says: {message}" if message else ""),
        "Change the arguments accordingly.",
    )


def _message(data: Mapping[str, Any]) -> str:
    errors = data.get("errors")
    if isinstance(errors, list) and errors and isinstance(errors[0], dict):
        return str(errors[0].get("detail") or errors[0].get("title") or "")[:300]
    return str(data.get("message") or "")[:300]


def _blocked(status: int) -> BpsError:
    return BpsError(
        "blocked",
        f"BPS answered with a web page instead of data (HTTP {status}).",
        "BPS does this for unknown references and for services that are down. Check the ref, "
        "then try again later.",
    )

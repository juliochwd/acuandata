"""Downloads and requests over HTTPS, to addresses that were agreed beforehand."""

from __future__ import annotations

import ssl
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import IO, Any
from urllib.parse import urlsplit

_CHUNK = 1 << 20


class RefusedAddress(OSError):
    """The address, or the one it redirects to, is not among the agreed ones."""


class TooLarge(OSError):
    """The answer is longer than allowed."""


def opener(allowed: Callable[[str], bool]) -> urllib.request.OpenerDirector:
    """An opener that follows a redirect only to an allowed host."""

    class Redirects(urllib.request.HTTPRedirectHandler):
        def redirect_request(
            self, req: urllib.request.Request, fp: IO[bytes], code: int, msg: str, headers: Any, newurl: str
        ) -> urllib.request.Request | None:
            check(newurl, allowed)
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=_ssl_context()), Redirects)


def check(url: str, allowed: Callable[[str], bool]) -> None:
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.username or not allowed(parts.hostname or ""):
        raise RefusedAddress("address not allowed")


def download(
    url: str, target: Path, *, allowed: Callable[[str], bool], limit: int, timeout: float = 60
) -> None:
    """Write the answer to `target`. Errors never contain the address, which may be a private link."""
    check(url, allowed)
    try:
        with opener(allowed).open(url, timeout=timeout) as answer, target.open("wb") as output:
            size = 0
            while chunk := answer.read(_CHUNK):
                size += len(chunk)
                if size > limit:
                    raise TooLarge("answer too large")
                output.write(chunk)
    except (RefusedAddress, TooLarge):
        raise
    except (OSError, ValueError) as error:
        raise OSError(type(error).__name__) from None


def _ssl_context() -> ssl.SSLContext:
    context = ssl.create_default_context()
    # Some Python builds on macOS ship without certificates; the system bundle fills the gap.
    system = Path("/etc/ssl/cert.pem")
    if not context.cert_store_stats().get("x509_ca") and system.is_file():
        context.load_verify_locations(cafile=str(system))
    return context

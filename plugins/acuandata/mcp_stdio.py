"""The Model Context Protocol over standard input and output, for servers that only offer tools.

Written with the standard library, so that nothing has to be downloaded to run the server. It speaks revision
2026-07-28, where every request carries its version, and the older revisions that start with `initialize`.
Specification: https://modelcontextprotocol.io/specification/2026-07-28
"""

from __future__ import annotations

import contextlib
import json
import sys
import threading
import traceback
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, BinaryIO, Callable

from arguments import ArgumentError, check

MODERN = ("2026-07-28",)
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
_META = "io.modelcontextprotocol/"
_HOUR_MS = 3_600_000

METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
UNSUPPORTED_VERSION = -32022


_current = threading.local()


def cancelled() -> bool:
    """Whether the client has cancelled the tool call that this thread is working on."""
    stop = getattr(_current, "stop", None)
    return stop is not None and stop.is_set()


class ToolFailure(Exception):
    """A failure the model can act on. Its text is shown as it is."""


@dataclass(frozen=True)
class Tool:
    name: str
    title: str
    description: str
    input_schema: Mapping[str, Any]
    output_schema: Mapping[str, Any]
    call: Callable[..., Mapping[str, Any]]
    read_only: bool = True

    def described(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "inputSchema": self.input_schema,
            "outputSchema": self.output_schema,
            "annotations": {
                "title": self.title,
                "readOnlyHint": self.read_only,
                "destructiveHint": False,
                "idempotentHint": self.read_only,
                "openWorldHint": True,
            },
        }


class _Refusal(Exception):
    """A request that breaks the rules of the protocol."""

    def __init__(self, code: int, message: str, data: Any = None) -> None:
        super().__init__(message)
        self.error = {"code": code, "message": message, **({} if data is None else {"data": data})}


def _is_id(value: Any) -> bool:
    return isinstance(value, (str, int)) and not isinstance(value, bool)


def _log(text: str) -> None:
    """A note for people. A closed error stream must not stop the server."""
    with contextlib.suppress(OSError, ValueError):
        print(text, file=sys.stderr)


def _encoded(message: Mapping[str, Any]) -> bytes:
    full = {"jsonrpc": "2.0", **message}
    try:
        return json.dumps(full, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    except UnicodeEncodeError:  # Half of a character, which UTF-8 cannot carry but an escape in JSON can.
        return json.dumps(full, separators=(",", ":")).encode("ascii")


class Server:
    def __init__(self, name: str, title: str, version: str, instructions: str, tools: Sequence[Tool]) -> None:
        self._info = {"name": name, "title": title, "version": version}
        self._instructions = instructions
        self._tools = {tool.name: tool for tool in tools}
        self._initialized = False
        self._running: dict[Any, threading.Event] = {}
        self._lock = threading.Lock()
        self._output: BinaryIO

    def run(self, source: BinaryIO | None = None, output: BinaryIO | None = None) -> None:
        """Answer requests until the client closes the input."""
        self._output = output or sys.stdout.buffer
        if output is None:
            sys.stdout = sys.stderr  # A stray print must not end up between the messages.
        for line in source or sys.stdin.buffer:
            if line.strip():
                self._receive(line)
        self._lock.acquire()  # For good, so that no thread is writing while the process ends.

    # -- messages -----------------------------------------------------------------------------------

    def _receive(self, line: bytes) -> None:
        try:
            message = json.loads(line)
        except (ValueError, RecursionError):  # The second for JSON nested thousands of levels deep.
            _log("Ignored a line that is not usable JSON.")
            return
        if not isinstance(message, dict) or not isinstance(message.get("method"), str):
            _log("Ignored a message that is not a request.")
            return
        method, params = message["method"], message.get("params")
        params = params if isinstance(params, dict) else {}
        if "id" not in message:
            if method == "notifications/cancelled":
                self._cancel(params.get("requestId"))
            return
        request = message["id"]
        if not _is_id(request):
            _log("Ignored a request whose id is neither text nor a number.")
            return
        try:
            modern = self._is_modern(method, params)
            if method == "tools/call":
                tool, arguments = self._requested(params)
                stop = threading.Event()
                with self._lock:
                    self._running[request] = stop
                # In its own thread, so that a slow answer from BPS does not hold up the other requests.
                threading.Thread(
                    target=self._call, args=(request, tool, arguments, modern, stop), daemon=True
                ).start()
                return
            result = self._answer(method, params, modern)
        except _Refusal as refusal:
            self._send({"id": request, "error": refusal.error})
        except Exception as error:  # Whatever a message holds, it must not stop the server.
            _log(f"{type(error).__name__} while answering a request.")
            self._send({"id": request, "error": {"code": INTERNAL_ERROR, "message": "Internal error"}})
        else:
            self._send({"id": request, "result": result})

    def _cancel(self, request: Any) -> None:
        if not _is_id(request):
            return
        with self._lock:
            stop = self._running.pop(request, None)
        if stop:
            stop.set()

    def _send(self, message: Mapping[str, Any], *, answers_call: bool = False) -> None:
        line = _encoded(message) + b"\n"
        with self._lock:
            if answers_call and self._running.pop(message["id"], None) is None:
                return  # Cancelled in the meantime.
            self._output.write(line)
            self._output.flush()

    # -- the two eras of the protocol -----------------------------------------------------------------

    def _is_modern(self, method: str, params: Mapping[str, Any]) -> bool:
        meta = params.get("_meta")
        version = meta.get(_META + "protocolVersion") if isinstance(meta, dict) else None
        if version is None:
            if self._initialized or method in ("initialize", "ping"):
                return False
            raise _Refusal(
                INVALID_PARAMS,
                f"_meta needs {_META}protocolVersion and {_META}clientCapabilities. "
                f"Supported: {', '.join(MODERN)}, or {', '.join(LEGACY)} after initialize.",
            )
        if not isinstance(version, str):
            raise _Refusal(INVALID_PARAMS, f"{_META}protocolVersion must be text.")
        if version not in MODERN:
            raise _Refusal(
                UNSUPPORTED_VERSION,
                "Unsupported protocol version",
                {"supported": list(MODERN), "requested": version},
            )
        if not isinstance(meta, dict) or not isinstance(meta.get(_META + "clientCapabilities"), dict):
            raise _Refusal(INVALID_PARAMS, f"_meta needs {_META}clientCapabilities.")
        return True

    def _answer(self, method: str, params: Mapping[str, Any], modern: bool) -> dict[str, Any]:
        if method == "tools/list":
            tools = {"tools": [tool.described() for tool in self._tools.values()]}
            return self._complete({**tools, "ttlMs": _HOUR_MS, "cacheScope": "public"}) if modern else tools
        if modern and method == "server/discover":
            return self._complete(
                {
                    "supportedVersions": list(MODERN),
                    "capabilities": {"tools": {}},
                    "instructions": self._instructions,
                    "ttlMs": _HOUR_MS,
                    "cacheScope": "public",
                }
            )
        if not modern and method == "ping":
            return {}
        if not modern and method == "initialize":
            self._initialized = True
            wanted = params.get("protocolVersion")
            return {
                "protocolVersion": wanted if wanted in LEGACY else LEGACY[0],
                "capabilities": {"tools": {}},
                "serverInfo": self._info,
                "instructions": self._instructions,
            }
        raise _Refusal(METHOD_NOT_FOUND, "Method not found", method)

    def _complete(self, result: Mapping[str, Any]) -> dict[str, Any]:
        return {"resultType": "complete", **result, "_meta": {_META + "serverInfo": self._info}}

    # -- tools --------------------------------------------------------------------------------------

    def _requested(self, params: Mapping[str, Any]) -> tuple[Tool, Mapping[str, Any]]:
        name, arguments = params.get("name"), params.get("arguments")
        if not isinstance(name, str) or name not in self._tools:
            raise _Refusal(INVALID_PARAMS, f"Unknown tool: {name}")
        if arguments is not None and not isinstance(arguments, dict):
            raise _Refusal(INVALID_PARAMS, "arguments must be an object")
        return self._tools[name], arguments or {}

    def _call(
        self, request: Any, tool: Tool, arguments: Mapping[str, Any], modern: bool, stop: threading.Event
    ) -> None:
        _current.stop = stop
        result: dict[str, Any]
        try:
            value = tool.call(**check(arguments, tool.input_schema))
            # Compact text for the model, the same object as structured content for the application.
            text = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        except (ArgumentError, ToolFailure) as failure:
            result = {"content": [{"type": "text", "text": str(failure)}], "isError": True}
        except Exception as error:
            # Only the place, because the text of an unforeseen error could hold anything.
            place = traceback.extract_tb(error.__traceback__)[-1]
            _log(f"{tool.name}: {type(error).__name__} in {place.name}, line {place.lineno}")
            text = (
                f"AcuanData failed unexpectedly ({type(error).__name__}). Try another table or fewer years."
            )
            result = {"content": [{"type": "text", "text": text}], "isError": True}
        else:
            result = {
                "content": [{"type": "text", "text": text}],
                "structuredContent": value,
                "isError": False,
            }
        self._send({"id": request, "result": self._complete(result) if modern else result}, answers_call=True)

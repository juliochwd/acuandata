"""The one exception type raised by this package."""

from __future__ import annotations


class BpsError(Exception):
    """A failure the caller can act on.

    `kind` is stable and meant for code. `message` says what went wrong and `hint` says what to do next.
    Neither ever contains the API key.
    """

    def __init__(self, kind: str, message: str, hint: str = "") -> None:
        self.kind = kind
        self.message = message
        self.hint = hint
        super().__init__(f"{message} {hint}".strip())

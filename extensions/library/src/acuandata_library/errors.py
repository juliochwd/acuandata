"""The exception types a caller has to handle."""


class LibraryError(Exception):
    """A failure the caller can act on: `message` says what went wrong, `hint` what to do next."""

    def __init__(self, message: str, hint: str = "") -> None:
        self.message = message
        self.hint = hint
        super().__init__(f"{message} {hint}".strip())


class ServiceError(LibraryError):
    """A model service cannot be used until the moment `until`.

    `passing` marks failures that a new attempt may solve. `model` is the only model concerned, or None when
    the whole service is.
    """

    def __init__(
        self, message: str, hint: str, *, until: float, passing: bool = False, model: str | None = None
    ) -> None:
        super().__init__(message, hint)
        self.until = until
        self.passing = passing
        self.model = model

"""Where the API key and the cache live."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from .errors import BpsError

KEY_HELP = (
    "Create a free key at https://webapi.bps.go.id/developer/ and give it to this program through the key "
    "field of the installed plugin or extension, the BPS_API_KEY environment variable, or the file {path}. "
    "Never paste a key into a chat."
)


def key_file() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "acuandata" / "bps_api_key"


def cache_dir() -> Path | None:
    """Folder for cached responses, or None when caching is switched off."""
    if os.environ.get("ACUANDATA_CACHE", "").lower() in {"off", "0", "false", "no"}:
        return None
    if os.environ.get("XDG_CACHE_HOME"):
        base = Path(os.environ["XDG_CACHE_HOME"])
    elif sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    else:
        base = Path.home() / ".cache"
    return base / "acuandata"


def load_key() -> str:
    """Return the API key from the plugin settings, else the environment, else the private key file."""
    path = key_file()
    key = (
        _given(os.environ.get("CLAUDE_PLUGIN_OPTION_BPS_API_KEY"))
        or _given(os.environ.get("BPS_API_KEY"))
        or (path.read_text(encoding="utf-8").strip() if path.is_file() else "")
    )
    if not key:
        raise BpsError("auth", "No BPS API key is configured.", KEY_HELP.format(path=path))
    return checked(key)


def save_key(key: str) -> Path:
    """Write the key to the private key file, readable only by its owner."""
    path = key_file()
    key = checked(key.strip())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as file:
        file.write(key + "\n")
    return path


def _given(value: str | None) -> str:
    """The value, or "" when the application passed the placeholder of an empty setting through unchanged."""
    value = (value or "").strip()
    return "" if value.startswith("${") else value


def checked(key: str) -> str:
    """The key, unless it cannot be a key of BPS."""
    if not re.fullmatch(r"[A-Za-z0-9]+", key):
        raise BpsError(
            "auth",
            "The BPS API key contains characters that BPS keys do not have.",
            "Copy the key again from https://webapi.bps.go.id/developer/ without quotes or spaces.",
        )
    return key

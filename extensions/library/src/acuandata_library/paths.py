"""Where the extension keeps its files. The same folders as the core of AcuanData, one level deeper."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _base(variable: str, fallback: str) -> Path:
    if os.environ.get(variable):
        return Path(os.environ[variable])
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home())
    return Path.home() / fallback


def data_dir() -> Path:
    """Publications the user added. Removing this folder removes them."""
    return _base("XDG_DATA_HOME", ".local/share") / "acuandata" / "library"


def cache_dir() -> Path:
    """The embedding model and the index. Everything here can be made again."""
    return _base("XDG_CACHE_HOME", ".cache") / "acuandata" / "library"


def knowledge_dirs() -> list[Path]:
    """Folders with knowledge files: ACUANDATA_KNOWLEDGE, or the references of the skill."""
    configured = os.environ.get("ACUANDATA_KNOWLEDGE", "").strip()
    if configured:
        return [Path(part).expanduser() for part in configured.split(os.pathsep) if part]
    for parent in Path(__file__).resolve().parents:
        folder = parent / "plugins/acuandata/skills/riset-bps/references"
        if folder.is_dir():
            return [folder]
    return []

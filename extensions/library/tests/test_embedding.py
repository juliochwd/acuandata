from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from acuandata_library import embedding, net
from acuandata_library.errors import LibraryError


def test_a_damaged_download_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file = tmp_path / "source"
    file.write_bytes(b"changed")

    def fake(url: str, target: Path, **_: object) -> None:
        target.write_bytes(file.read_bytes())

    monkeypatch.setattr(net, "download", fake)
    with pytest.raises(LibraryError, match="damaged"):
        embedding.install(tmp_path / "model")
    assert not list((tmp_path / "model").iterdir())
    wanted = embedding.ModelFile("x", "https://h/x", hashlib.sha256(b"changed").hexdigest(), 7)
    monkeypatch.setattr(embedding, "MODEL_FILES", (wanted,))
    embedding.install(tmp_path / "model")
    assert embedding.installed(tmp_path / "model")


def test_a_failed_download_is_explained(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_: object, **__: object) -> None:
        raise OSError("TimeoutError")

    monkeypatch.setattr(net, "download", fail)
    with pytest.raises(LibraryError, match="could not be downloaded"):
        embedding.install(tmp_path / "model")
    assert not embedding.installed(tmp_path / "model")

"""Keeps every vector and every score that was computed before.

A change in a file then costs only the changed passages, and a repeated question costs no request at all.
Texts and questions are stored as checksums, never in readable form.
"""

from __future__ import annotations

import contextlib
import hashlib
import sqlite3
import threading
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

import numpy as np

from .embedding import Embedder, Vectors

_CHUNK = 64  # Stored after every so many texts, so that an interrupted run continues where it stopped.


class Store:
    """A small table of checksums and bytes in one SQLite file, which several processes may use."""

    def __init__(self, file: Path) -> None:
        self._file = file
        file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            self._create()
        except sqlite3.DatabaseError:  # Everything in it can be computed again.
            file.unlink(missing_ok=True)
            self._create()

    def _create(self) -> None:
        with self._open() as database:
            database.execute(
                "CREATE TABLE IF NOT EXISTS entries (key BLOB PRIMARY KEY, value BLOB) WITHOUT ROWID"
            )

    @contextlib.contextmanager
    def _open(self) -> Iterator[sqlite3.Connection]:
        database = sqlite3.connect(self._file, timeout=30)
        try:
            with database:
                yield database
        finally:
            database.close()

    def get(self, keys: Sequence[bytes]) -> dict[bytes, bytes]:
        found: dict[bytes, bytes] = {}
        with self._open() as database:
            for start in range(0, len(keys), 500):
                part = keys[start : start + 500]
                marks = ",".join("?" * len(part))
                query = f"SELECT key, value FROM entries WHERE key IN ({marks})"  # noqa: S608 - only marks
                found.update(database.execute(query, part).fetchall())
        return found

    def put(self, entries: dict[bytes, bytes]) -> None:
        with self._open() as database:
            database.executemany("INSERT OR REPLACE INTO entries VALUES (?, ?)", entries.items())


def checksum(*parts: str) -> bytes:
    digest = hashlib.sha256()
    for part in parts:
        encoded = part.encode()
        digest.update(len(encoded).to_bytes(8, "big") + encoded)
    return digest.digest()


class StoredEmbedder:
    """An embedder that remembers."""

    def __init__(self, embedder: Embedder, store: Store) -> None:
        self.name = embedder.name
        self.dimension = embedder.dimension
        self._embedder = embedder
        self._store = store
        self._lock = threading.Lock()  # LightRAG asks for several groups at once, which may overlap.

    def passages(self, texts: Sequence[str]) -> Vectors:
        with self._lock:
            return self._get("passage", texts, self._embedder.passages)

    def queries(self, texts: Sequence[str]) -> Vectors:
        return self._get("query", texts, self._embedder.queries)

    def _get(self, kind: str, texts: Sequence[str], compute: Callable[[Sequence[str]], Vectors]) -> Vectors:
        keys = [checksum(self.name, kind, text) for text in texts]
        size = self.dimension * 4
        found = {key: value for key, value in self._store.get(keys).items() if len(value) == size}
        missing = [
            (key, text) for key, text in dict(zip(keys, texts, strict=True)).items() if key not in found
        ]
        for start in range(0, len(missing), _CHUNK):
            part = missing[start : start + _CHUNK]
            made = compute([text for _, text in part])
            new = {key: row.astype("<f4").tobytes() for (key, _), row in zip(part, made, strict=True)}
            self._store.put(new)
            found |= new
        rows = [np.frombuffer(found[key], dtype="<f4") for key in keys]
        return np.stack(rows).astype(np.float32) if rows else np.zeros((0, self.dimension), dtype=np.float32)

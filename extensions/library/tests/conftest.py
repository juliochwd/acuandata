"""Fakes that stand in for the models, so that the tests need neither a download nor a key."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

import numpy as np
import pytest

from acuandata_library.embedding import Vectors, normalized
from acuandata_library.errors import LibraryError
from acuandata_library.library import Library, Models

POVERTY = """\
# Kemiskinan

Catatan umum tentang kemiskinan.

## Garis Kemiskinan
Istilah lain: GK; batas miskin
Terkait: Persentase Penduduk Miskin (P0); Judul yang Tidak Ada
Tabel: var:0000:182; var:0000:195
Sumber: BPS, "Kemiskinan Makro", https://www.bps.go.id/a (diakses 2026-12-23)

**Definisi.** Nilai rupiah pengeluaran minimum per orang per bulan.

## Persentase Penduduk Miskin (P0)
Istilah lain: P0; angka kemiskinan
Terkait: Garis Kemiskinan
Tabel: var:0000:192
Sumber: BPS, https://www.bps.go.id/b (diakses 2026-12-23)

**Definisi.** Bagian penduduk yang pengeluarannya di bawah garis kemiskinan.
"""
LABOUR = """\
# Ketenagakerjaan

## Tingkat Pengangguran Terbuka (TPT)
Istilah lain: TPT; pengangguran
Tabel: var:0000:543
Sumber: BPS, https://www.bps.go.id/c (diakses 2026-12-23)

**Definisi.** Penganggur dibagi angkatan kerja.
"""


class FakeEmbedder:
    """Texts that share words get similar vectors."""

    def __init__(self, name: str = "fake", dimension: int = 64) -> None:
        self.name = name
        self.dimension = dimension
        self.passage_count = 0
        self.query_calls = 0
        self.broken: LibraryError | None = None

    def passages(self, texts: Sequence[str]) -> Vectors:
        self.passage_count += len(texts)
        return self._embed(texts)

    def queries(self, texts: Sequence[str]) -> Vectors:
        self.query_calls += 1
        return self._embed(texts)

    def _embed(self, texts: Sequence[str]) -> Vectors:
        if self.broken:
            raise self.broken
        rows = np.full((len(texts), self.dimension), 0.01, dtype=np.float32)
        for row, text in zip(rows, texts, strict=True):
            for word in re.findall(r"\w+", text.lower()):
                row[int(hashlib.sha256(word.encode()).hexdigest(), 16) % self.dimension] += 1
        return normalized(rows)


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for variable in ("OPENROUTER_API_KEY", "ACUANDATA_LIBRARY_MODELS", "ACUANDATA_KNOWLEDGE"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))


@pytest.fixture
def knowledge(tmp_path: Path) -> Path:
    folder = tmp_path / "knowledge"
    folder.mkdir()
    (folder / "kemiskinan.md").write_text(POVERTY, encoding="utf-8")
    (folder / "tenaga-kerja.md").write_text(LABOUR, encoding="utf-8")
    return folder


Make = Callable[..., Library]


@pytest.fixture
def make(tmp_path: Path, knowledge: Path) -> Iterator[Make]:
    """Creates libraries on the same files, as a restarted server would."""
    opened: list[Library] = []

    def create(*embedders: FakeEmbedder, reranker: object = None) -> Library:
        models = Models(
            [(f"model {e.name}", e.name, lambda e=e: e) for e in embedders],
            reranker,  # type: ignore[arg-type]
        )
        library = Library([knowledge], tmp_path / "library", tmp_path / "library-cache", models)
        opened.append(library)
        return library

    yield create
    for library in opened:
        library.close()


# The lines that show a PDF to be a publication of BPS.
IMPRINT = ["Badan Pusat Statistik", "Nomor Publikasi: 07000.2401"]


def pdf(pages: Sequence[Sequence[str]]) -> bytes:
    """A small PDF with the given lines on each page."""
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    kids = []
    for lines in pages:
        shown = "".join(f"({line.replace('(', '[').replace(')', ']')}) Tj T* " for line in lines)
        stream = f"BT /F1 10 Tf 14 TL 50 800 Td {shown}ET".encode("latin-1")
        objects.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream))
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents %d 0 R "
            b"/Resources << /Font << /F1 3 0 R >> >> >>" % len(objects)
        )
        kids.append(len(objects))
    objects[1] = (
        f"<< /Type /Pages /Count {len(kids)} /Kids [{' '.join(f'{k} 0 R' for k in kids)}] >>".encode()
    )
    result = b"%PDF-1.4\n"
    offsets = []
    for number, content in enumerate(objects, 1):
        offsets.append(len(result))
        result += b"%d 0 obj\n%s\nendobj\n" % (number, content)
    start = len(result)
    result += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    result += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    return result + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        start,
    )

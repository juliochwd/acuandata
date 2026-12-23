from __future__ import annotations

from pathlib import Path

import pytest

from acuandata_library import net, publications
from acuandata_library.corpus import read_publications
from acuandata_library.errors import LibraryError
from conftest import IMPRINT, pdf

SOURCE = "Badan Pusat Statistik. (2014). IPM 2013. https://www.bps.go.id/id/publication/x.html"
CHAPTERS = ["umur harapan hidup", "melek huruf", "lama sekolah", "daya beli", "peringkat", "catatan teknis"]


@pytest.fixture
def report(tmp_path: Path) -> Path:
    file = tmp_path / "laporan.pdf"
    pages = [
        ["Indeks 2013", f"Bab tentang {name}.", f"Papua {n},75 57,25 57,90"]
        for n, name in enumerate(CHAPTERS)
    ]
    file.write_bytes(pdf([IMPRINT, *pages]))
    return file


def test_text_is_stored_by_page_without_tables_and_headers(tmp_path: Path, report: Path) -> None:
    added = publications.add(report, tmp_path / "p", title=" IPM  2013 ", source=SOURCE, ref="pub:0000:1")
    assert added == ("IPM 2013", 7, 7)
    passages = read_publications(tmp_path / "p")
    assert [passage.page for passage in passages] == [1, 2, 3, 4, 5, 6, 7]
    assert [passage.text for passage in passages[1:]] == [f"Bab tentang {name}." for name in CHAPTERS]
    assert passages[0].sources == (SOURCE,)
    assert passages[0].ref == "pub:0000:1"


def test_words_cut_at_the_end_of_a_line_are_joined() -> None:
    assert publications.clean("dihitung dari sen-\nsus penduduk") == "dihitung dari sensus penduduk"


def test_the_same_title_replaces_the_text_and_can_be_removed(tmp_path: Path, report: Path) -> None:
    folder = tmp_path / "p"
    for _ in range(2):
        publications.add(report, folder, title="IPM 2013", source=SOURCE)
    assert len(list(folder.iterdir())) == 1
    publications.remove(folder, "IPM 2013")
    assert not list(folder.iterdir())
    with pytest.raises(LibraryError, match="no publication"):
        publications.remove(folder, "IPM 2013")


def test_a_title_cannot_leave_the_folder(tmp_path: Path, report: Path) -> None:
    publications.add(report, tmp_path / "p", title="../../etc/x", source=SOURCE)
    assert [file.parent for file in tmp_path.rglob("*.json")] == [tmp_path / "p"]


@pytest.mark.parametrize(
    ("content", "title", "source", "words"),
    [
        (pdf([["Teks"]]), "  ", SOURCE, "no title"),
        (pdf([["Teks"]]), "T", "https://example.org/bps.go.id", "no address"),
        (pdf([["Teks"]]), "T", "https://bps.go.id.example.org/x", "no address"),
        (pdf([[]]), "T", SOURCE, "only images"),
        (b"bukan pdf", "T", SOURCE, "cannot be read"),
        (None, "T", SOURCE, "no file"),
    ],
)
def test_unusable_publications_are_explained(
    tmp_path: Path, content: bytes | None, title: str, source: str, words: str
) -> None:
    file = tmp_path / "x.pdf"
    if content is not None:
        file.write_bytes(content)
    with pytest.raises(LibraryError, match=words):
        publications.add(file, tmp_path / "p", title=title, source=source)
    assert not (tmp_path / "p").exists()


@pytest.mark.parametrize(
    "pages",
    [
        [["Surat perjanjian kerja", "Gaji pokok per bulan"]],
        [["Skripsi", "Data diambil dari Badan Pusat Statistik."]],
        [["Katalog toko buku"], ["Badan Pusat Statistik"]],
        [["Isi"]] * 10 + [IMPRINT],
    ],
)
def test_private_documents_stay_out_whatever_their_citation_says(
    tmp_path: Path, pages: list[list[str]]
) -> None:
    file = tmp_path / "x.pdf"
    file.write_bytes(pdf(pages))
    with pytest.raises(LibraryError, match="does not show that BPS published it"):
        publications.add(file, tmp_path / "p", title="T", source=SOURCE)
    assert not (tmp_path / "p").exists()


def test_a_file_that_came_from_bps_needs_no_imprint(tmp_path: Path) -> None:
    file = tmp_path / "x.pdf"
    file.write_bytes(pdf([["Teks"]]))
    assert publications.add(file, tmp_path / "p", title="T", source=SOURCE, downloaded=True).pages == 1


def test_only_bps_is_asked_for_files(tmp_path: Path) -> None:
    for url in ("https://example.org/a.pdf", "http://www.bps.go.id/a.pdf", "https://bps.go.id.example.org/a"):
        with pytest.raises(LibraryError, match="Only files from"):
            publications.fetch(url, tmp_path / "x.pdf")


def test_a_failed_download_does_not_repeat_the_private_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Broken:
        def open(self, url: str, timeout: float) -> None:
            raise OSError(f"cannot open {url}")

    monkeypatch.setattr(net, "opener", lambda allowed: Broken())
    with pytest.raises(LibraryError) as caught:
        publications.fetch("https://webapi.bps.go.id/download.php?f=SECRET", tmp_path / "x.pdf")
    assert "SECRET" not in str(caught.value)

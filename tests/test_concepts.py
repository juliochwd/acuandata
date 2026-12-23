"""Notes on what an indicator means, and which tables they are shown with."""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import pytest

from bps_core import concepts
from bps_core.dataset import Selection
from bps_core.errors import BpsError
from bps_core.service import Service


@pytest.fixture
def examples(monkeypatch: pytest.MonkeyPatch) -> None:
    found = concepts.notes(Path(__file__).parent / "konsep")
    monkeypatch.setattr(concepts, "notes", lambda: found)


@pytest.mark.usefixtures("examples")
def test_a_table_gets_only_the_notes_that_name_it() -> None:
    assert concepts.for_table("var:0000:1") == [
        {
            "ref": "concept:garis-uji",
            "name": "Garis Uji (GUJ)",
            "match": concepts._CHECKED,
            "meaning": "Nilai yang memisahkan uji.",
            "pitfalls": "Bukan angka uji.",
        }
    ]
    assert concepts.for_table("var:3500:1") == []  # The same number at another office is another table.
    assert concepts.for_table("var:0000:24")[0]["pitfalls"] == "| Lama | Baru |\n| tabel 24 | tabel 1721 |"


@pytest.mark.usefixtures("examples")
def test_links_that_rest_on_a_title_say_so(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        concepts, "by_title", lambda: {"var:0000:2": "Angka Uji per Kapita", "var:0000:3": ""}
    )
    linked = concepts.for_table("var:0000:2")[0]
    assert linked["ref"] == "concept:angka-uji-per-kapita"
    assert "not confirmed" in linked["match"]
    assert concepts.for_table("var:0000:3") == []
    assert concepts.unexplained("var:0000:3")
    assert not concepts.unexplained("var:0000:4")


@pytest.mark.usefixtures("examples")
def test_data_come_with_the_meaning_of_the_indicator(
    service: Service, monkeypatch: pytest.MonkeyPatch
) -> None:
    ref = "var:3500:497"
    assert concepts.NO_NOTE in service.describe(ref)["next_step"]
    note = dataclasses.replace(concepts.notes()[0], tables=(ref,))
    monkeypatch.setattr(concepts, "notes", lambda: (note,))
    described = service.describe(ref)
    assert described["concepts"][0]["pitfalls"] == "Bukan angka uji."
    assert concepts.NO_NOTE not in described["next_step"]
    figures = service.data(ref, Selection(2025, 2025))
    assert figures["concepts"] == described["concepts"]


@pytest.mark.usefixtures("examples")
def test_notes_are_found_by_any_name_and_name_their_sources(service: Service) -> None:
    listing = service.lookup("concept", "test line")
    assert listing["items"][0]["ref"] == "concept:garis-uji"
    assert service.lookup("concept", "uji dibagi penduduk")["items"][0]["title"] == "Angka Uji per Kapita"
    note = service.document("concept:garis-uji")
    assert "Bukan angka uji" in note["summary"]
    assert note["related"] == ["var:0000:1", "concept:angka-uji | Angka Uji"]
    assert note["source"]["page_url"] == "https://www.bps.go.id/id/publication/uji.html"
    assert note["source"]["accessed_at"] == "2026-12-23"
    assert "not a text of BPS" in note["warnings"][0]
    assert service.lookup("concept", "xyz")["items"] == []
    with pytest.raises(BpsError, match="no note"):
        service.document("concept:xyz")


def test_lookup_says_when_no_note_is_about_the_words(service: Service) -> None:
    other = service.lookup("concept", "rasio dokter per penduduk")
    assert other["items"]
    assert "No note is about 'rasio dokter per penduduk'" in other["warnings"][0]
    assert service.lookup("concept", "rasio jenis kelamin")["warnings"] == []


def test_lookup_ends_with_the_metadata_pages_of_bps(service: Service) -> None:
    items = service.lookup("concept", "andil inflasi")["items"]
    page = next(item for item in items if item["ref"] is None)
    assert page["title"] == "Andil Inflasi"
    assert str(page["url"]).startswith("https://sirusa.web.bps.go.id/metadata/indikator/")


def test_the_map_of_tables_names_existing_notes() -> None:
    names = {note.name for note in concepts.notes()}
    named = {ref for note in concepts.notes() for ref in note.tables}
    links = concepts.by_title()
    assert set(links.values()) - {""} <= names
    assert not [ref for ref, name in links.items() if not name and ref in named]
    assert len(links) > 1000


def test_every_note_can_be_used() -> None:
    notes = concepts.notes()
    assert len({note.ref for note in notes}) == len(notes)
    for note in notes:
        if note.sources:
            assert "https://" in note.sources, note.name
            assert re.search(r"diakses \d{4}-\d{2}-\d{2}", note.sources), note.name
        else:
            assert note.file == "pergantian-metode.md", note.name  # Its rows name the notes with the sources.
        assert len(note.text) > 50 and "@@" not in note.text, note.name
        for ref in note.tables:
            shown = next((c for c in concepts.for_table(ref) if c["ref"] == note.ref), None)
            assert shown is None or len(shown["meaning"] + shown["pitfalls"]) > 20, note.name
        for ref in note.tables:
            assert re.fullmatch(r"(var|static):\d{4}:\d+|sdgs:\d+|census:\w+:\d+|simdasi:\d{4}:\S+", ref), ref

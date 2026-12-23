from __future__ import annotations

import json
from pathlib import Path

import pytest

from acuandata_library import corpus
from acuandata_library.errors import LibraryError
from acuandata_library.graph import graph_data


def test_concepts_are_read_with_their_labelled_lines(knowledge: Path) -> None:
    found = corpus.read_knowledge([knowledge])
    line = next(concept for concept in found.concepts if concept.name == "Garis Kemiskinan")
    assert line.aliases == ["GK", "batas miskin"]
    assert line.related == ["Persentase Penduduk Miskin (P0)", "Judul yang Tidak Ada"]
    assert line.tables == ["var:0000:182", "var:0000:195"]
    passage = next(p for p in found.passages if p.id == line.passages[0])
    assert passage.heading == "Kemiskinan > Garis Kemiskinan"
    assert passage.text == "**Definisi.** Nilai rupiah pengeluaran minimum per orang per bulan."
    assert passage.sources == ('BPS, "Kemiskinan Makro", https://www.bps.go.id/a (diakses 2026-12-23)',)
    assert found.passages[0].concept is None  # The text before the first heading is kept as well.


def test_only_relations_between_known_concepts_reach_the_graph(knowledge: Path) -> None:
    data = graph_data(corpus.read_knowledge([knowledge]))
    assert [(r["src_id"], r["tgt_id"]) for r in data["relationships"]] == [
        ("Garis Kemiskinan", "Persentase Penduduk Miskin (P0)")
    ]
    assert len(data["entities"]) == 3
    known = {chunk["source_id"] for chunk in data["chunks"]}
    assert all(entity["source_id"] in known for entity in data["entities"])


def test_ordinary_markdown_is_accepted(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("---\nname: x\n---\nHanya satu alinea.\n", encoding="utf-8")
    (tmp_path / "b.md").write_text(
        "# T\n\n## Kosong\n\n## Isi\n\nLihat https://bps.go.id/x.\n### Rinci\n\nBagian rinci.\n"
    )
    (tmp_path / "README.md").write_text("# About this folder\n\nNot knowledge.\n", encoding="utf-8")
    found = corpus.read_knowledge([tmp_path])
    assert [p.text for p in found.passages] == [
        "Hanya satu alinea.",
        "Lihat https://bps.go.id/x.",
        "Bagian rinci.",
    ]
    assert [concept.name for concept in found.concepts] == ["Isi"]
    assert found.passages[2].heading == "T > Isi > Rinci"
    assert found.passages[2].sources == ("https://bps.go.id/x",)


@pytest.mark.parametrize(
    "text", ["kata " * 900, "Kalimat ini cukup panjang. " * 200, "x" * 5000, "a\n\n" * 50]
)
def test_long_text_is_split_without_loss(text: str) -> None:
    parts = corpus.split(text)
    assert all(len(part) <= corpus.PASSAGE_CHARS for part in parts)
    if len(text) > 200:
        assert "".join("".join(parts).split()) == "".join(text.split())


def test_a_damaged_publication_is_named(tmp_path: Path) -> None:
    (tmp_path / "rusak.json").write_text(json.dumps({"title": "x"}))
    with pytest.raises(LibraryError, match=r"rusak\.json"):
        corpus.read_publications(tmp_path)

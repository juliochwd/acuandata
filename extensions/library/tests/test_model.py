"""Runs the real local model: uv run pytest -m model. It downloads 135 MB once."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from acuandata_library import embedding

pytestmark = pytest.mark.model
FOLDER = Path.home() / ".cache" / "acuandata" / "library" / "model"
# The first numbers of the vector on x86-64. Other processors round differently, but only a little.
REFERENCE = [0.0738, -0.0184, -0.0552, -0.1138, 0.0473, -0.0319, -0.0067, 0.0158]


@pytest.fixture(scope="module")
def model() -> embedding.E5Embedder:
    embedding.install(FOLDER)
    return embedding.E5Embedder(FOLDER)


def test_similar_meaning_gives_similar_vectors(model: embedding.E5Embedder) -> None:
    passages = model.passages(
        [
            "Penganggur adalah penduduk umur 15 tahun ke atas yang mencari pekerjaan atau menyiapkan usaha.",
            "Produksi padi dihitung dari luas panen sawah dikali hasil ubinan, dalam gabah kering giling.",
            "Garis Kemiskinan adalah pengeluaran minimum untuk makanan 2.100 kilokalori dan bukan makanan.",
        ]
    )
    for question, expected in (
        ("orang yang belum punya kerja", 0),
        ("berapa ton hasil sawah petani", 1),
        ("batas belanja orang miskin", 2),
    ):
        assert int(np.argmax(passages @ model.queries([question])[0])) == expected


def test_vectors_do_not_depend_on_the_processor_or_the_group(model: embedding.E5Embedder) -> None:
    alone = model.passages(["Garis Kemiskinan"])[0]
    together = model.passages(["Garis Kemiskinan", "Produksi padi menurut provinsi dan kabupaten " * 20])[0]
    assert float(alone @ together) > 0.99
    assert np.allclose(alone[: len(REFERENCE)], REFERENCE, atol=0.02)

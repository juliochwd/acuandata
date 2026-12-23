"""Numbers and labels as BPS spells them."""

from __future__ import annotations

import pytest

from bps_core.dataset import Selection, choose, choose_years, merge_flags, signals, years_text
from bps_core.errors import BpsError
from bps_core.models import Flag
from bps_core.text import indonesian_number, label, lines, plain, table_grid


@pytest.mark.parametrize(
    ("text", "decimals", "expected"),
    [
        ("1.088,78", None, 1088.78),
        ("666.633", None, 666633),
        ("18,60", None, 18.6),
        ("-0,44", None, -0.44),
        ("0", None, 0),
        ("1.234.567", 0, 1234567),
        ("1.234", 3, None),  # Three decimals written with a dot, or a thousand: not certain, so not read.
        ("...", None, None),
        ("–", None, None),
        ("NA", None, None),
        ("12,3*", None, None),
        ("4 522", None, None),
        ("1.23", None, None),
        ("", None, None),
    ],
)
def test_indonesian_numbers(text: str, decimals: int | None, expected: float | None) -> None:
    assert indonesian_number(text, decimals) == expected


def test_labels_and_markup() -> None:
    assert label("Maret/<i>March</i>") == "Maret"
    assert label("Maret/<i>March</i>", "en") == "March"
    assert label("<b>Kota Malang</b>") == "Kota Malang"
    assert label(None) == ""
    assert plain("&lt;p&gt;Garis &amp;amp; angka&lt;/p&gt;") == "Garis & angka"
    assert lines("<p>satu</p><ul><li>dua</li></ul>-") == ["satu", "dua"]


def test_merged_cells_keep_columns_aligned() -> None:
    markup = (
        "<style>td{}</style><table><tr><td rowspan=2>Tahun</td><td colspan=2>Miskin</td></tr>"
        "<tr><td>Kota</td><td>Desa</td></tr><tr><td>2025</td><td>7,68</td><td>22,66</td></tr>"
        "<tr><td></td><td></td><td></td></tr></table>"
    )
    assert table_grid(markup) == [
        ["Tahun", "Miskin", "Miskin"],
        ["Tahun", "Kota", "Desa"],
        ["2025", "7,68", "22,66"],
    ]


def test_years() -> None:
    assert years_text([2023, 2019, 2020, 2021]) == ["2019-2021", "2023"]
    assert choose_years([2020, 2021, 2023], Selection()) == ([2023], [])
    assert choose_years([2020, 2021, 2023], Selection(end_year=2021)) == ([2021], [])
    years, warnings = choose_years([2020, 2021, 2023], Selection(2021, 2024))
    assert years == [2021, 2023]
    assert warnings == ["Not published in this table: 2022, 2024."]


def test_label_choice_prefers_exact_matches() -> None:
    labels = [("1", "Malang"), ("2", "Kota Malang"), ("3", "Kediri")]
    warnings: list[str] = []
    assert choose(labels, [], "row", warnings) is None
    assert choose(labels, ["Kabupaten Malang"], "row", warnings) == {"1"}
    assert choose(labels, ["Kab. Malang"], "row", warnings) == {"1"}
    assert choose(labels, ["Kota  Malang", "kediri"], "row", warnings) == {"2", "3"}
    assert warnings == []
    with pytest.raises(BpsError, match="no row 'Blitar'"):
        choose(labels, ["Kediri", "Blitar"], "row", warnings)


def test_a_name_that_other_rows_hold_as_well_is_never_taken_silently() -> None:
    labels = [("3204", "Bandung"), ("3217", "Bandung Barat"), ("3273", "Kota Bandung"), ("9999", "INDONESIA")]
    warnings: list[str] = []
    assert choose(labels, ["bandung"], "row", warnings) == {"3204"}
    assert warnings == [
        "'bandung' was read as Bandung (3204). Not included, although the name is in them: Bandung Barat "
        "(3217); Kota Bandung (3273). If the city is meant, ask for 'Kota bandung'."
    ]
    warnings.clear()
    assert choose(labels[1:], ["Bandung"], "row", warnings) == {"3217", "3273"}
    assert "fits 2 row labels, and all of them are included" in warnings[0]
    warnings.clear()
    assert choose([("61", "Semester 1 (Maret)")], ["Maret"], "period", warnings) == {"61"}
    assert warnings == [
        "No period is called 'Maret'. It was read as Semester 1 (Maret). Check that this is what is meant."
    ]


def test_a_part_of_a_word_is_no_match() -> None:
    labels = [("1", "Kota Manado"), ("2", "B A T A M"), ("3", "Nigeria"), ("4", "Triwulan II")]
    assert choose(labels, ["batam"], "row", []) == {"2"}
    for text in ("mana", "Niger", "Triwulan I", "nad"):
        with pytest.raises(BpsError, match=f"no row '{text}'"):
            choose(labels, [text], "row", [])


def test_choose_ignores_spacing_only_in_names() -> None:
    labels = [("1", "D I YOGYAKARTA"), ("2", "Kota Yogyakarta"), ("3", "5-9")]
    assert choose(labels, ["DI Yogyakarta"], "row", []) == {"1"}
    assert choose(labels, ["D.I. Yogyakarta"], "row", []) == {"1"}
    assert choose([("2100", "KEP. RIAU")], ["Kepulauan Riau"], "row", []) == {"2100"}
    with pytest.raises(BpsError):
        choose(labels, ["59"], "row", [])


@pytest.mark.parametrize(
    "note",
    [
        "2026: Angka sangat sangat sementara",
        "Data September adalah Angka Sangat Sementara 2014 berdasarkan pengolahan 18,4% dokumen",
        "1. Produksi padi Januari-Desember adalah angka sementara",
        "Tahun 2011-2014: Data estimasi dengan ragam fertilitas konstan",
        "Jumlah Penduduk Hasil Proyeksi Menurut Provinsi",
        "*) Sementara",
    ],
)
def test_preliminary_and_projected_figures_are_noticed(note: str) -> None:
    assert [text.split(":")[0] for text in signals([note])] == ["Status"]


@pytest.mark.parametrize(
    "note",
    [
        "Angkatan kerja adalah penduduk usia kerja yang bekerja atau punya pekerjaan namun sementara tidak "
        "bekerja, dan pengangguran.",
        "Pekerjaan itu ditugaskan kepada seseorang yang sedang bekerja atau yang sementara tidak bekerja",
        "Untuk sementara waktu kantor pindah",
    ],
)
def test_people_who_are_away_from_work_are_no_preliminary_figures(note: str) -> None:
    assert signals([note]) == []


def test_gaps_from_a_large_sampling_error_are_explained() -> None:
    note = "Data tidak dapat ditampilkan karena Relative Standard Error (RSE) hasil estimasi terlalu tinggi"
    assert [text.split(":")[0] for text in signals([note])] == ["Sampling error"]


def test_signals_quote_the_note_that_caused_them() -> None:
    found = signals(["Tahun dasar 2022=100", "2024: Angka sementara", "Sumber: BPS"])
    assert len(found) == 2
    assert '"Tahun dasar 2022=100"' in found[0]
    assert signals(["Persentase Penduduk Miskin"]) == []
    weights = signals(["Agustus 2023 dst dibobot dengan proyeksi penduduk SP2020"])
    assert len(weights) == 1
    assert weights[0].startswith("Weights:")


def test_repeated_flags_are_merged() -> None:
    def flag(row: str, column: str) -> Flag:
        return {"row": row, "column": column, "mark": "*", "meaning": "sementara"}

    assert merge_flags([flag("a", "x"), flag("b", "x")], 2, 3) == [flag("(all rows)", "x")]
    assert merge_flags([flag("a", "x"), flag("a", "y")], 5, 2) == [flag("a", "(all columns)")]
    assert merge_flags([flag("a", "x")], 5, 2) == [flag("a", "x")]

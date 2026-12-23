"""Levels of regions, and rankings that neither a cut-off list nor a mixed one can spoil."""

from __future__ import annotations

from dataclasses import replace

import pytest

from bps_core import ranking, regions
from bps_core.dataset import Selection
from bps_core.errors import BpsError
from bps_core.models import Cell, DataResult
from bps_core.service import Service

POVERTY = "var:0000:621"  # Provinces, regencies and cities in one list of 552 rows.
UNEMPLOYMENT = "var:0000:2824"
DISTRICTS = "simdasi:3302:WVRlTTcySlZDa3lUcFp6czNwbHl4QT09"


def ranked(service: Service, ref: str, limit: int = 3, **wanted: str | tuple[str, ...] | int) -> DataResult:
    return service.data(ref, Selection(**wanted), limit=limit)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("code", "level"),
    [
        *(("0", "national"), ("9999", "national"), ("0000000", "national")),
        *(("35", "province"), ("3500", "province"), ("3500000", "province")),
        *(("3507", "regency"), ("3302000", "regency"), ("3573", "city"), ("3302060", "district")),
        *(("", None), ("A1", None), ("123", None)),
    ],
)
def test_codes_show_their_level(code: str, level: str | None) -> None:
    assert ranking.level_of(code) == level


def test_a_mixed_table_says_so_and_names_the_level_of_each_row(service: Service) -> None:
    result = service.data(POVERTY, Selection())
    assert result["columns"] == ["code", "Provinsi/Kabupaten/Kota", "level", "year", "value"]
    assert result["rows"][0][:3] == ["1100", "ACEH", "province"]
    assert result["rows"][1][:3] == ["1101", "Simeulue", "regency"]
    assert result["warnings"][0].startswith("Mixed levels: the rows hold provinces, regencies or cities.")
    assert result["truncated"] and "set sort" in str(result["next_step"])
    assert any(text.startswith("Mixed levels") for text in service.describe(POVERTY)["warnings"])


def test_the_highest_regency_is_found_behind_the_cut(service: Service) -> None:
    top = ranked(service, POVERTY, sort="highest", level="regency_or_city")
    assert top["total_rows"] == 514
    assert top["columns"] == ["code", "Provinsi/Kabupaten/Kota", "year", "value"]
    assert top["rows"][0] == ["9606", "Intan Jaya", 2026, 43.74]
    # Every figure of the table, sorted here a second time, has the same three at the top.
    every = service.data(POVERTY, Selection(level="regency_or_city"), limit=1000)["rows"]
    assert top["rows"] == sorted(every, key=lambda row: -float(row[-1] or 0))[:3]
    assert top["rows"][0] not in service.data(POVERTY, Selection())["rows"]
    lowest = ranked(service, POVERTY, sort="lowest", level="city")
    assert [row[1] for row in lowest["rows"]] == ["Kota Denpasar", "Kota Balikpapan", "Kota Depok"]


def test_different_levels_are_not_ranked_together(service: Service) -> None:
    with pytest.raises(BpsError, match=r"mix provinces, regencies or cities.*Set level to one of"):
        ranked(service, POVERTY, sort="highest")
    with pytest.raises(BpsError, match=r"no rows.*level district\. Its levels: province \(38\)"):
        ranked(service, POVERTY, level="district")
    with pytest.raises(BpsError, match="None of the chosen rows is of the level city"):
        ranked(service, POVERTY, level="city", rows=("Jawa Timur",))
    with pytest.raises(BpsError, match="rows are no regions"):
        ranked(service, "var:0000:1975", level="province")


def test_rows_that_differ_in_two_things_are_not_ranked(service: Service) -> None:
    with pytest.raises(BpsError, match=r"differ in more than one thing.*category \(Perkotaan, Perdesaan"):
        ranked(service, "var:0000:192", sort="lowest")
    with pytest.raises(BpsError, match=r"year \(2025, 2026\)"):
        ranked(service, POVERTY, sort="highest", level="city", start_year=2025)


def test_totals_stay_out_of_a_ranking(service: Service) -> None:
    provinces = ranked(service, "var:0000:192", 38, sort="lowest", categories=("Jumlah",), start_year=2026)
    assert provinces["total_rows"] == 38
    assert provinces["warnings"][0].endswith("38 rows with a figure. Left out as totals: INDONESIA.")
    regencies = ranked(service, "var:3500:497", 38, sort="highest")
    assert [row[1] for row in regencies["rows"][:2]] == ["Sampang", "Bangkalan"]
    assert regencies["total_rows"] == 38 and "Jawa Timur" not in [row[1] for row in regencies["rows"]]
    districts = ranked(
        service, DISTRICTS, 27, sort="highest", categories=("Kepadatan Penduduk per km persegi",)
    )
    assert districts["total_rows"] == 27
    assert districts["warnings"][0].endswith("Left out as totals: Banyumas.")


def test_a_region_with_two_codes_is_ranked_once(service: Service) -> None:
    every = service.data(UNEMPLOYMENT, Selection(2025, 2025, categories=("Jumlah",)), limit=1000)
    assert [row[1] for row in every["rows"]].count("Kota Sorong") == 2
    assert any(text.startswith("Old and new codes: 26 regions") for text in every["warnings"])
    top = ranked(
        service,
        UNEMPLOYMENT,
        1000,
        sort="highest",
        level="regency_or_city",
        categories=("Jumlah",),
        start_year=2025,
        end_year=2025,
    )
    assert top["total_rows"] == 514
    assert [row[:2] for row in top["rows"][:2]] == [["8171", "Kota Ambon"], ["9271", "Kota Sorong"]]
    assert "under an old and a new code, but counted once here: 26." in top["warnings"][0]


def test_unemployment_by_regency_is_not_called_preliminary(service: Service) -> None:
    warnings = service.data(UNEMPLOYMENT, Selection(2025, 2025))["warnings"]
    assert not any(text.startswith("Status:") for text in warnings)


def test_years_of_one_region_can_be_ranked(service: Service) -> None:
    years = ranked(
        service,
        "var:0000:192",
        sort="highest",
        rows=("Bali",),
        categories=("Jumlah",),
        periods=("Maret",),
        start_year=2024,
    )
    figures = [float(row[-1] or 0) for row in years["rows"]]
    assert len(figures) > 1 and figures == sorted(figures, reverse=True)
    # Intan Jaya stands under its old and its new code. Both are the same region.
    papua = ranked(
        service, UNEMPLOYMENT, sort="highest", rows=("Intan Jaya",), categories=("Jumlah",), start_year=2024
    )
    assert {row[3] for row in papua["rows"]} == {2024, 2025} and papua["total_rows"] == 2


def test_a_table_with_several_columns_needs_one_for_a_ranking(service: Service) -> None:
    with pytest.raises(BpsError, match=r"one column of figures.*Jumlah Penduduk \[ribu\]; Laju"):
        ranked(service, DISTRICTS, sort="highest")
    with pytest.raises(BpsError, match="cannot be ranked"):
        ranked(service, "trade:export:annual:09:country", sort="highest", start_year=2024, end_year=2024)


def test_names_that_a_city_and_a_regency_share_come_with_their_level(service: Service) -> None:
    result = service.data("census:sp2020:1", Selection(area="Jawa Timur", categories=("Total",)))
    malang = [row for row in result["rows"] if row[1] == "MALANG"]
    assert [row[:3] for row in malang] == [["3507", "MALANG", "regency"], ["3573", "MALANG", "city"]]
    assert any("'MALANG' stands for 2 places" in text and "city 3573" in text for text in result["warnings"])


def test_a_stated_level_picks_the_region(service: Service) -> None:
    def rows(ref: str, name: str, **wanted: str) -> list[list[Cell]]:
        return [row[:2] for row in service.data(ref, Selection(rows=(name,), **wanted))["rows"]]  # type: ignore[arg-type]

    assert rows(POVERTY, "Kabupaten Gorontalo") == [["7502", "Gorontalo"]]
    assert rows(POVERTY, "Provinsi Gorontalo") == [["7500", "GORONTALO"]]
    assert rows(POVERTY, "Kota Gorontalo") == [["7571", "Kota Gorontalo"]]
    assert len(rows(POVERTY, "Gorontalo")) == 2
    # The census writes the regency and the city as MALANG.
    census = {"area": "Jawa Timur"}
    assert {code for code, _ in rows("census:sp2020:1", "Kota Malang", **census)} == {"3573"}
    assert {code for code, _ in rows("census:sp2020:1", "Kab. Malang", **census)} == {"3507"}
    assert {code for code, _ in rows("census:sp2020:1", "Malang", **census)} == {"3507", "3573"}


def test_rows_with_names_only_get_a_level(service: Service) -> None:
    # Many tables of provincial offices have row numbers instead of region codes.
    rows = {
        "1": "Boalemo",
        "2": "Gorontalo",
        "3": "Kota Gorontalo",
        "4": "Kab. Bone Bolango",
        "5": "Gorontalo",
    }
    levels = ranking.by_label(service.client, "7500", rows)
    assert levels["1"] == levels["4"] == "regency" and levels["3"] == "city"
    assert ranking.totals(regions.resolve(service.client, "7500"), rows, levels) >= {"5"}
    assert ranking.by_label(service.client, "0000", {"1": "Padi", "2": "Jagung", "3": "Kedelai"}) == {}
    inflation = {
        "1": "KAB ACEH TENGAH",
        "2": "MEULABOH",
        "3": "KOTA MEDAN",
        "4": "KOTA JAKARTA",
        "5": "KOTA BATU",
    }
    levels = ranking.by_label(service.client, "0000", inflation)
    assert levels == {"1": "regency", "3": "city", "4": "city", "5": "city"}
    left_out = ranking.unplaced(inflation, levels, ())
    assert left_out == [
        "Left out, because their level is not known: MEULABOH. Check whether they belong to it."
    ]


def test_rows_that_are_no_regions_are_ranked_without_their_total(service: Service) -> None:
    result = ranked(service, "var:0000:1070", sort="highest", start_year=2024, end_year=2024, limit=30)
    names = [row[1] for row in result["rows"]]
    assert names[:2] == ["I. Penerimaan Dalam Negeri", "1. Penerimaan Perpajakan"] and "Jumlah" not in names
    text = result["warnings"][0]
    assert "Left out as totals: Jumlah. BPS can list a group beside its members" in text
    assert "Check that the rows are of one kind before you name the highest." in text


def test_the_area_of_a_table_without_levels_is_its_total(service: Service) -> None:
    result = ranked(service, "var:3302:33", sort="highest", start_year=2025, categories=("Jumlah",))
    assert "Kabupaten Banyumas" not in [row[1] for row in result["rows"]]
    assert "Left out as totals: Kabupaten Banyumas." in result["warnings"][0]


def test_rows_of_an_unknown_level_stay_and_are_named(service: Service) -> None:
    chosen = Selection(2026, 2026, categories=("Jumlah",))
    provinces = service.dataset("var:0000:192", chosen)
    levels = {code: level for code, level in provinces.levels.items() if code != "5100"}
    rows = [*provinces.rows, ["1", "RATA-RATA", *provinces.rows[0][2:]]]
    result = ranking.ranked(replace(provinces, rows=rows, levels=levels), "lowest")
    assert result.rows[0][1] == "BALI"
    assert "Left out as totals: INDONESIA, RATA-RATA. Their level is not known: BALI." in result.warnings[0]


def test_a_plus_sign_does_not_make_a_total(service: Service) -> None:
    result = ranked(
        service,
        "var:0000:1666",
        sort="highest",
        start_year=2014,
        end_year=2014,
        periods=("Triwulan II",),
        limit=30,
    )
    assert result["rows"][1][1] == "b. Belanja Pegawai + Penyusutan" and result["rows"][1][-1] == 6.3
    assert "Left out" not in result["warnings"][0] and "may stand for" in result["warnings"][0]


def test_equal_figures_do_not_make_a_total(service: Service) -> None:
    result = ranked(service, "var:0000:331", sort="highest", start_year=2014, end_year=2014, limit=50)
    assert result["rows"][0][1] == "Australia" and "Australia" not in result["warnings"][0]


def test_a_number_beside_a_percentage_is_no_total(service: Service) -> None:
    ages = "var:3200:777"
    with pytest.raises(BpsError, match=r"category \(Jumlah PNS, Persentase PNS\)"):
        ranked(service, ages, sort="highest", start_year=2022, end_year=2022)
    result = ranked(service, ages, sort="highest", start_year=2022, end_year=2022, categories=("Jumlah PNS",))
    assert result["total_rows"] == 12 and "Left out as totals: Jumlah." in result["warnings"][0]


def test_a_category_for_all_others_is_no_rival_of_them(service: Service) -> None:
    result = ranked(service, "var:0000:192", sort="highest", rows=("INDONESIA",), start_year=2026)
    assert [row[2] for row in result["rows"]] == ["Perdesaan", "Perkotaan"]
    assert "Left out as totals: Jumlah." in result["warnings"][0]


@pytest.mark.parametrize(
    ("names", "clear"),
    [
        (("GRAND TOTAL", "Malaysia", "A S E A N", "TOTAL ASIA (Excl.ASEAN)"), {"GRAND TOTAL"}),
        (("Laki-laki", "Perempuan", "Laki-laki + Perempuan"), {"Laki-laki + Perempuan"}),
        (("Kota", "Desa", "Kota+Desa"), {"Kota+Desa"}),
        (("Laki-laki", "Perempuan", "Jumlah/Total"), {"Jumlah/Total"}),
        (("Januari", "Februari", "Tahunan"), {"Tahunan"}),
        # In doubt a name stays in the ranking.
        (("Semusim", "Tahunan", "Lainnya"), set()),
        (("Jumlah", "Persentase"), set()),
        (("Laki-laki", "Jumlah"), set()),
        (("Laki-laki", "Perempuan", "Jumlah", "Rasio Jenis Kelamin"), set()),
        (("SMA", "Diploma + Universitas", "SMP"), set()),
        (("Umum dan Agama", "Kejuruan", "Umum"), set()),
        (("Jumlah Penduduk", "Luas Wilayah", "Total Fertility Rate"), set()),
        (("PDB", "Produk Nasional Bruto", "Pendapatan Nasional"), set()),
        (("Tertinggi", "Terendah", "Rata-rata"), set()),
    ],
)
def test_only_names_that_say_so_are_totals(names: tuple[str, ...], clear: set[str]) -> None:
    assert ranking._clear_totals(names) == clear


@pytest.mark.parametrize(
    ("name", "unclear"),
    [
        *(("TOTAL ASIA (Excl.ASEAN)", True), ("5.Total Ekspor", True), ("Semua Pelanggan", True)),
        *(("C. PRODUK DOMESTIK BRUTO", True), ("INDEKS UMUM (1+2+3)", True), ("Umum", True)),
        *(("PDRB Tanpa Migas", True), ("Rata-Rata", True), ("INFLASI NASIONAL", False)),
        *(("Umum dan Agama", False), ("Bank Umum", False), ("25+", False), ("Rata-Rata Lama Sekolah", False)),
        *(("C. Industri Pengolahan", False), ("Pendapatan Nasional", False)),
    ],
)
def test_names_that_may_stand_for_several_rows(name: str, unclear: bool) -> None:
    assert bool(ranking._GROUP.match(ranking._key(name))) is unclear


def test_indonesia_is_a_country_among_countries(service: Service) -> None:
    nation = regions.resolve(service.client, "Indonesia")
    countries = {"1": "Malaysia", "4": "Indonesia", "9": "GRAND TOTAL"}
    assert "4" not in ranking.totals(nation, countries, {})
    assert "9" in ranking.totals(nation, {"1": "Jawa", "9": "Indonesia"}, {})

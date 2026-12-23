"""Every kind of table, read from recorded answers and compared with figures BPS publishes."""

from __future__ import annotations

from typing import Any

import pytest

from bps_core import dynamic, regions, trade
from bps_core.client import BpsClient, Reply
from bps_core.dataset import Selection, choose_years, over_total, signals
from bps_core.errors import BpsError
from bps_core.models import DataResult
from bps_core.refs import Ref
from bps_core.service import Service
from conftest import Replay

POVERTY = "var:3500:497"
DISTRICTS = "simdasi:3302:WVRlTTcySlZDa3lUcFp6czNwbHl4QT09"
POVERTY_YEARBOOK = "simdasi:3500:dmhsbUpvaVJRT1lrd1M5S1ljOXp0UT09"


def column(result: DataResult, name: str) -> list[Any]:
    index = result["columns"].index(name)
    return [row[index] for row in result["rows"]]


def test_dynamic_table_over_more_years_than_one_request_allows(service: Service, replay: Replay) -> None:
    wanted = Selection(2019, 2025, rows=("Provinsi Jawa Timur", "Kota Malang"))
    result = service.data(POVERTY, wanted)
    assert result["columns"] == ["code", "Kab/Kota", "year", "value"]
    assert [row[1:] for row in result["rows"] if row[1] == "Jawa Timur"] == [
        ["Jawa Timur", 2019, 10.37],
        ["Jawa Timur", 2020, 11.09],
        ["Jawa Timur", 2021, 11.4],
        ["Jawa Timur", 2022, 10.38],
        ["Jawa Timur", 2023, 10.35],
        ["Jawa Timur", 2024, 9.79],
        ["Jawa Timur", 2025, 9.5],
    ]
    assert result["total_rows"] == 14
    data_requests = [request for request in replay.requests if "/model/data/" in request]
    assert len(data_requests) == 3
    assert len(result["source"]["api_urls"]) == 3


def test_a_figure_larger_than_its_total_is_reported(service: Service) -> None:
    # In 2025 one district of Banyumas has 75,722.0 thousand people, and the whole regency 1,865.3.
    whole = service.data(DISTRICTS, Selection())
    wrong = [text for text in whole["warnings"] if "Larger than its total" in text]
    assert len(wrong) == 1
    assert "Kemranjen has 75,722.0 in 'Jumlah Penduduk' of 2025, but the total is 1,865.3" in wrong[0]
    assert ["3302060", "Kemranjen", 2025, 75722.0] in [row[:4] for row in whole["rows"]]
    other = service.data(DISTRICTS, Selection(rows=("Sokaraja",)))
    assert not [text for text in other["warnings"] if "Larger than its total" in text]


def test_only_sums_can_be_larger_than_their_total() -> None:
    people = {"A": 10.0, "B": 12.0, "C": 8.0, "D": 20.0, "E": 50_000.0}
    assert over_total(people, 100.0) == "E"
    assert over_total({**people, "E": 50.0}, 100.0) is None
    density = {"A": 40.0, "B": 90.0, "C": 80.0, "D": 95.0, "E": 7000.0}
    assert over_total(density, 100.0) is None
    balance = {"A": -10.0, "B": 40.0, "C": 20.0, "D": 20.0, "E": 200.0}
    assert over_total(balance, 100.0) is None


def test_a_figure_larger_than_its_total_is_reported_in_dynamic_tables() -> None:
    names = ["A", "B", "C", "D", "E", "Jumlah"]
    labels = [{"val": number, "label": name} for number, name in enumerate(names, 1)]
    one = {"turvar": [{"val": 0, "label": "Tidak ada"}], "turtahun": [{"val": 0, "label": "Tahun"}]}
    data = {
        "var": [{"val": 7, "label": "Penduduk", "unit": "Ribu"}],
        "vervar": labels,
        "tahun": [{"val": 125, "label": "2025"}],
        **one,
        "datacontent": dict(zip([f"{n}701250" for n in range(1, 7)], [10, 12, 8, 20, 50_000, 100])),
    }
    ref = Ref("var", "3500", "7")
    table = dynamic._decode(Reply(data, "x", 1798002000.0, False), ref)
    assert (
        "E has 50,000 in 2025 Tahun, but the total is 100" in dynamic._too_large(ref, table, table.values)[0]
    )
    assert dynamic._too_large(ref, table, table.values[:4]) == []


def test_the_latest_year_of_a_yearbook_is_the_latest_with_figures(service: Service) -> None:
    # BPS lists 2026 for this table, but every cell of it is empty.
    result = service.data(DISTRICTS, Selection())
    assert set(column(result, "year")) == {2025}
    assert "BPS lists 2026 without figures. 2025 is the latest year with figures." in result["warnings"]
    assert result["source"]["period"] == "2025"
    assert result["source"]["page_url"].endswith("?year=2025")
    asked = service.data(DISTRICTS, Selection(2025, 2026))
    assert asked["empty"] == ["2026"]
    assert asked["source"]["page_url"].endswith("?year=2025")
    assert "without figures" in service.describe(DISTRICTS)["warnings"][0]


def test_places_with_the_same_name_are_told_apart(service: Service) -> None:
    result = service.data(DISTRICTS, Selection(rows=("Banyumas",)))
    assert column(result, "code") == ["3302110", "3302000"]
    assert any("'Banyumas' stands for 2 places" in text for text in result["warnings"])


def test_a_start_after_the_last_year_names_only_the_year_asked_for() -> None:
    with pytest.raises(BpsError, match=r"in this table from 2026 on\. Years available: 2018-2023"):
        choose_years(range(2018, 2024), Selection(2026))


def test_a_classification_of_hotels_is_no_change_of_method() -> None:
    assert signals(["Jumlah Hotel Menurut Klasifikasi Bintang"]) == []
    assert "Method" in signals(["Menggunakan Klasifikasi Baku Lapangan Usaha Indonesia 2020"])[0]
    assert "Method" in signals(["Terdapat perubahan klasifikasi yang digunakan"])[0]


def test_a_change_of_unit_between_years_is_reported(service: Service) -> None:
    # Up to 2025 the table holds thousands of people, for 2026 people, and BPS states thousands for both.
    result = service.data("var:0000:1975", Selection(2026, 2026))
    assert [row[2:] for row in result["rows"] if row[1] == "Indonesia"] == [[2026, 287198383]]
    warning = next(text for text in result["warnings"] if "same unit" in text)
    assert "2026 are about 1,010 times those of 2025" in warning and "Ribu Jiwa" in warning
    unchanged = service.data("var:0000:1975", Selection(2025, 2025))
    assert not [text for text in unchanged["warnings"] if "same unit" in text]


def test_yearbook_figures_under_the_wrong_columns_are_reported(service: Service) -> None:
    # Reasons for not seeing a doctor: in 2023 the total of 100 stands in the column before the last two.
    ref = "simdasi:0000:elphU2NQeHZPQlhkRlZ5b1k2cUFwZz09"
    shifted = service.data(ref, Selection(2023, 2023, rows=("Indonesia",)))
    assert [text for text in shifted["warnings"] if "2023 are probably under the wrong columns" in text]
    correct = service.data(ref, Selection(2021, 2021, rows=("Indonesia",)))
    assert not [text for text in correct["warnings"] if "wrong columns" in text]
    assert "bergeser" in correct["concepts"][0]["pitfalls"]


def test_source_has_everything_a_citation_needs(service: Service) -> None:
    source = service.data(POVERTY, Selection(2025, 2025))["source"]
    assert source["publisher"] == "Badan Pusat Statistik Provinsi Jawa Timur"
    assert source["unit"] == "Persen"
    assert source["accessed_at"] == "2026-12-23T12:00:00+07:00"
    year = str(source["last_updated"])[:4]
    assert source["citation"] == (
        f"Badan Pusat Statistik Provinsi Jawa Timur. ({year}). Persentase Penduduk Miskin Menurut "
        "Kabupaten/Kota di Jawa Timur. Diakses 23 Desember 2026, dari https://jatim.bps.go.id/id/statistics-table/2/"
        "NDk3IzI=/persentase-penduduk-miskin-menurut-kabupaten-kota-di-jawa-timur.html"
    )
    assert source["attribution"] == "Layanan ini menggunakan API Badan Pusat Statistik (BPS)."


def test_without_years_only_the_latest_year_is_returned(service: Service) -> None:
    result = service.data(POVERTY, Selection())
    assert len(set(column(result, "year"))) == 1
    assert service.describe(POVERTY)["years"][-1].endswith(str(column(result, "year")[0]))


def test_an_empty_latest_year_is_skipped_and_named(service: Service) -> None:
    result = service.data("var:0000:96", Selection())
    assert set(column(result, "year")) == {2013}
    assert "BPS lists 2014 without figures. 2013 is the latest year with figures." in result["warnings"]


def test_monthly_table_reports_periods_without_figures(service: Service) -> None:
    result = service.data("var:0000:1", Selection(2025, 2025, rows=("INDONESIA",)))
    assert result["columns"][-3:] == ["year", "period", "value"]
    assert column(result, "period")[:2] == ["Januari", "Februari"]
    assert "2025 Tahunan" in result["empty"]
    assert None not in column(result, "value")


def test_paging_through_rows(service: Service) -> None:
    whole = service.data(POVERTY, Selection(2025, 2025))
    first = service.data(POVERTY, Selection(2025, 2025), limit=10)
    rest = service.data(POVERTY, Selection(2025, 2025), offset=10, limit=1000)
    assert first["truncated"]
    assert "offset 10" in str(first["next_step"])
    assert first["rows"] + rest["rows"] == whole["rows"]
    assert not whole["truncated"]


@pytest.mark.parametrize(
    ("ref", "selection", "kind", "text"),
    [
        ("var:3500:99999", Selection(), "not_found", "Search again"),
        (POVERTY, Selection(1990, 1991), "no_data", "2012-2026"),
        (POVERTY, Selection(2025, 2020), "invalid_request", "after end_year"),
        (POVERTY, Selection(2025, 2025, rows=("Kabupaten Sumenap",)), "unknown_label", "Sumenep"),
        ("static:0000:99999999", Selection(), "not_found", "no static table"),
        ("simdasi:3500:AAAA", Selection(), "not_found", "no yearbook table"),
        ("brs:0000:2487", Selection(), "invalid_ref", "not a table"),
        ("poverty in Jatim", Selection(), "invalid_ref", "var:3500:497"),
    ],
)
def test_failures_say_what_to_do(
    service: Service, ref: str, selection: Selection, kind: str, text: str
) -> None:
    with pytest.raises(BpsError) as caught:
        service.data(ref, selection)
    assert caught.value.kind == kind
    assert text in str(caught.value)


def test_partly_published_years_are_named(service: Service) -> None:
    result = service.data(POVERTY, Selection(2009, 2013, rows=("Jawa Timur",)))
    assert "Not published in this table: 2009-2011." in result["warnings"]


def test_yearbook_table_keeps_gaps_and_explains_them(service: Service) -> None:
    result = service.data(POVERTY_YEARBOOK, Selection(2023, 2025))
    rows = {(row[1], row[2]): row[3:] for row in result["rows"]}
    assert rows["Maret", 2025] == [576188, 534771, 1641.18, 2234.7, 3875.88, 7.0, 12.86, 9.5]
    assert rows["September", 2023] == [None] * 8
    assert result["flags"] == [
        {"row": "2023 September", "column": "(all columns)", "mark": "...", "meaning": "Data tidak tersedia"}
    ]
    assert "Susenas" in str(result["source"]["survey"])
    assert result["source"]["page_url"].startswith("https://jatim.bps.go.id/id/statistics-table/3/")


def test_yearbook_pages_need_the_year_in_their_address(service: Service) -> None:
    result = service.data(POVERTY_YEARBOOK, Selection(2023, 2025))
    assert result["source"]["page_url"].endswith(".html?year=2025")
    assert any("one page per year" in warning for warning in result["warnings"])


def test_new_provinces_have_tables_published_by_their_former_office(service: Service) -> None:
    region = regions.resolve(service.client, "Papua Barat Daya")
    assert (region.code, region.domain) == ("9200", "9100")
    source = service.describe("simdasi:9200:ZjZ6MXlacGJNR0JaaHBPRSs0TzNUdz09")["source"]
    assert source["publisher"] == "Badan Pusat Statistik Provinsi Papua Barat"
    assert source["region"] == "Papua Barat Daya"
    assert source["page_url"].startswith("https://papuabarat.bps.go.id/")


def test_the_two_poverty_tables_agree(service: Service) -> None:
    dynamic = service.data(POVERTY, Selection(2023, 2025, rows=("Jawa Timur",)))
    yearbook = service.data(POVERTY_YEARBOOK, Selection(2023, 2025, rows=("Maret",)))
    assert column(dynamic, "value") == column(yearbook, "Persentase Penduduk Miskin - Perkotaan+Perdesaan")


def test_static_table_is_passed_on_as_text(service: Service) -> None:
    result = service.data("static:0000:1494", Selection())
    title, header = result["rows"][0], result["rows"][2]
    assert title[1:] == [None] * 8
    assert header == ["Tahun", "Kota", "Desa", "Kota+Desa", "Kota", "Desa", "Kota+Desa", "Kota", "Desa"]
    assert ["1976", "10,00", "44,20", "54,20", "38,80", "40,40", "40,10", "4 522", "2 849"] in result["rows"]


def test_census_of_a_regency_is_taken_from_its_province(service: Service) -> None:
    result = service.data("census:sp2020:1", Selection(area="Sampang", categories=("Total",)))
    assert [(row[0], row[-1]) for row in result["rows"]] == [("3527", 969694)]
    assert "[Sensus Penduduk 2020]" in result["source"]["citation"]


def test_census_of_a_province(service: Service) -> None:
    result = service.data("census:sp2020:1", Selection(area="Jatim", categories=("Total",)))
    assert result["rows"][0] == ["35", "JAWA TIMUR", "province", "Total", "2020", 40665696]
    assert result["total_rows"] == 39
    regencies = [row[-1] for row in result["rows"][1:]]
    assert sum(value for value in regencies if isinstance(value, int)) == 40665696


def test_census_rows_name_their_indicator(service: Service) -> None:
    result = service.data("census:st2023:241", Selection(area="Kalimantan Barat", rows=("Sambas",)))
    assert result["columns"] == ["code", "area", "indicator", "period", "value"]
    figures = dict(zip(column(result, "indicator"), column(result, "value")))
    assert len(figures) == result["total_rows"] == 10
    assert figures["Jumlah Rumah Tangga Usaha Pertanian"] == 98533
    assert figures["Jumlah Rumah Tangga Petani Tanaman Pangan"] == 57270
    one = service.data(
        "census:st2023:241",
        Selection(area="Kalimantan Barat", categories=("Jumlah Rumah Tangga Petani Perkebunan",)),
    )
    assert ["6101", "SAMBAS", "Jumlah Rumah Tangga Petani Perkebunan", "2023", 65118] in one["rows"]
    assert set(column(one, "indicator")) == {"Jumlah Rumah Tangga Petani Perkebunan"}


def test_two_census_figures_for_one_label_are_reported(service: Service) -> None:
    result = service.data("census:st2023:229", Selection(rows=("Papua Pegunungan",)))
    assert column(result, "value") == [220058, 0, 2]
    assert any("more than one figure for the same labels" in text for text in result["warnings"])
    other = service.data("census:st2023:229", Selection(rows=("Bali",)))
    assert not [text for text in other["warnings"] if "more than one figure" in text]


def test_sdgs_dataset_gives_the_latest_year_unless_asked_for_more(service: Service) -> None:
    latest = service.data("sdgs:2", Selection())
    years = {str(period)[-4:] for period in column(latest, "period")}
    assert years == {latest["source"]["period"]}
    assert service.data("sdgs:2", Selection(2019))["total_rows"] > latest["total_rows"]


def test_sdgs_dataset(service: Service) -> None:
    result = service.data("sdgs:2", Selection(2019, 2019))
    assert column(result, "period") == ["Maret 2019"] * 6  # BPS has no September 2019 in this dataset.
    assert result["rows"][0][-1] == 11.6
    assert result["notes"][0].startswith("SDGs indicator 1.2.1*: Persentase penduduk")
    assert any("no unit and no definition" in warning for warning in result["warnings"])


def test_trade_totals_add_up(service: Service) -> None:
    selection = Selection(2024, 2024)
    total = service.trade("export", ["09"], selection)
    by_country = service.trade("export", ["09"], selection, group_by=["country"], limit=1000)
    assert total["total_rows"] == 1
    assert sum(float(value or 0) for value in column(by_country, "value_usd")) == pytest.approx(
        float(total["rows"][0][1] or 0)
    )
    assert sum(int(count or 0) for count in column(by_country, "bps_rows")) == total["rows"][0][-1]
    assert any("sums made by this tool" in warning for warning in total["warnings"])
    assert service.data(total["source"]["ref"], selection)["rows"] == total["rows"]


def test_trade_with_a_country_does_not_look_like_the_total(service: Service) -> None:
    selection = Selection(2024, 2024)
    total = service.trade("export", ["09"], selection)
    result = service.trade("export", ["09"], Selection(2024, 2024, categories=("Mesir",)))
    assert float(result["rows"][0][1] or 0) < float(total["rows"][0][1] or 0)
    for text in (result["title"], result["source"]["title"], result["source"]["citation"]):
        assert "ke negara Mesir" in text
    assert "not the total of Indonesia" in result["warnings"][0]
    assert result["source"]["ref"] == "trade:export:annual:09::country=Mesir"
    assert service.data(result["source"]["ref"], selection)["rows"] == result["rows"]
    assert "negara" not in total["source"]["citation"]


def test_trade_names_every_place_that_fits_a_short_name(service: Service) -> None:
    selection = Selection(2024, 2024, categories=("Mesir",), rows=("Tanjung",))
    result = service.trade("export", ["09"], selection, group_by=["port"])
    ports = column(result, "port")
    assert len(ports) > 1
    assert any(f"'Tanjung' fits {len(ports)} port labels" in text for text in result["warnings"])
    assert "ke negara Mesir, melalui pelabuhan " in result["title"]
    again = service.data(result["source"]["ref"], Selection(2024, 2024))
    assert again["rows"] == result["rows"] and again["source"]["ref"] == result["source"]["ref"]


def test_a_country_without_records_does_not_become_another_one(service: Service) -> None:
    def exports_to(name: str) -> DataResult:
        return service.trade("export", ["09"], Selection(2024, 2024, categories=(name,)))

    assert "ke negara Nigeria" in exports_to("Nigeria")["title"]
    with pytest.raises(BpsError, match=r"no records of export for HS 09 in 2024 with the country NIGER\."):
        exports_to("Niger")
    with pytest.raises(BpsError, match="something else: Korea Selatan"):
        exports_to("Korea Utara")
    assert "It was read as Korea Selatan" in exports_to("Korea")["warnings"][1]
    assert exports_to("Cina")["rows"] == exports_to("Tiongkok")["rows"]
    assert "two countries of this name" in exports_to("Kongo")["warnings"][1]


def test_missing_weights_are_not_counted_as_zero() -> None:
    names = {"kodehs": "[09] Kopi", "ctr": "Korea, Rep: Selatan", "pod": "X", "tahun": "2024"}
    rows = [{**names, "value": 5.5, "netweight": None}, {**names, "value": 1, "netweight": ""}]

    class Client(BpsClient):
        def get(self, path: str, query: object = None, *, ttl: float = 0) -> Reply:
            listed = [{"page": 1, "pages": 1, "total": 1}, [{"year": "2024"}]]
            return Reply({"data": listed if "year-exim" in path else rows}, path, 1798002000.0, False)

    ref = trade.make_ref("export", "annual", ["09"], [])
    result = trade.get(Client(), ref, Selection(2024, 2024, categories=("Korea, Rep: Selatan",)))
    assert result.rows == [[2024, 6.5, None, 2]]
    assert "2 of 2 BPS rows have no weight. The sums leave them out." in result.warnings
    assert result.source["ref"] == "trade:export:annual:09::country=Korea%2C Rep%3A Selatan"
    again = trade.get(Client(), Ref("trade", "", result.source["ref"][6:]), Selection(2024, 2024))
    assert again.rows == result.rows and again.source["ref"] == result.source["ref"]


def test_a_heading_is_the_sum_of_the_codes_below_it(service: Service) -> None:
    result = service.trade("export", ["0901"], Selection(2024, 2024))
    by_code = service.trade("export", ["0901"], Selection(2024, 2024), group_by=["hs"])
    assert sum(float(value or 0) for value in column(by_code, "value_usd")) == pytest.approx(
        float(result["rows"][0][1] or 0)
    )
    assert any("HS 0901 is the sum of the codes below it in HS2022" in text for text in result["warnings"])
    with pytest.raises(BpsError, match="no HS codes below 0999"):
        service.trade("export", ["0999"], Selection(2024, 2024))


def test_trade_codes_are_checked_before_asking(service: Service, replay: Replay) -> None:
    for codes in (["09", "09011110"], ["090"], [], ["abc"]):
        with pytest.raises(BpsError):
            service.trade("export", codes, Selection())
    assert replay.requests == []


def test_descriptions_carry_units_notes_and_labels(service: Service) -> None:
    assert service.describe(POVERTY)["dimensions"][0]["total"] == 39
    table = service.describe("var:3400:142")
    assert table["notes"] == ["Survei Sosial Ekonomi Nasional, Badan Pusat Statistik Provinsi D I Yogyakarta"]
    yearbook = service.describe(POVERTY_YEARBOOK)
    assert yearbook["columns"][0]["unit"] == "Rp"
    assert "2100 kilokalori" in str(yearbook["columns"][0]["definition"])


def test_base_year_is_flagged(service: Service) -> None:
    table = service.describe("var:0000:2262")
    assert any(warning.startswith("Base year") for warning in table["warnings"])


def test_row_numbers_and_rules_per_year_are_pointed_out(service: Service) -> None:
    poverty = service.data("var:7300:440", Selection(2024, 2026, rows=("Bone",)))
    assert poverty["rows"] == [
        ["11", "Bone", 2024, 9.58],
        ["11", "Bone", 2025, 9.13],
        ["11", "Bone", 2026, 8.99],
    ]
    assert "not the BPS region code" in poverty["warnings"][0]
    people = service.data("var:7300:83", Selection(2024, 2026, rows=("Bone",)))
    assert [row[-1] for row in people["rows"]] == [830.12, 837.1, 844]
    assert any("Rules differ by year" in text for text in people["warnings"])


def test_what_bps_does_not_state_is_said_and_not_guessed(service: Service) -> None:
    poverty = service.data("var:3400:142", Selection(2025, 2025))
    assert poverty["definition"] is None
    assert any("sends no definition with this table" in warning for warning in poverty["warnings"])
    assert any("with the year only" in warning for warning in poverty["warnings"])
    explained = service.describe("var:0000:1709")  # Its notes hold a definition, but it has no unit.
    assert any("sends no unit with this table" in warning for warning in explained["warnings"])


def test_old_tables_are_pointed_out(service: Service) -> None:
    old = service.data("var:0000:1325", Selection(2018, 2018))
    assert any("newest figures here are for 2018" in warning for warning in old["warnings"])
    assert not any("newest figures here" in w for w in service.describe("var:3500:497")["warnings"])


def test_yearbook_figures_come_with_the_definitions_of_their_columns(service: Service) -> None:
    ref = next(
        str(item["ref"]) for item in service.browse("yearbook", "Jatim", "miskin")["items"] if item["ref"]
    )
    described = service.describe(ref)
    known = [column["name"] for column in described["columns"] if column["definition"]]
    unknown = [column["name"] for column in described["columns"] if not column["definition"]]
    result = service.data(ref, Selection())
    assert all(f"{name}: " in str(result["definition"]) for name in known)
    assert bool(unknown) == any("sends no definition for" in warning for warning in result["warnings"])

"""Searching, browsing, lookups, documents and references."""

from __future__ import annotations

import pytest

from bps_core import catalog, refs, regions
from bps_core.client import Page, Reply
from bps_core.errors import BpsError
from bps_core.service import Service


def test_search_returns_refs_the_other_tools_accept(service: Service) -> None:
    found = service.search("persentase penduduk miskin", region="Jatim")
    listed = [item["ref"] for item in found["items"]]
    assert "var:3500:497" in listed
    assert all(refs.parse(str(ref), service.client) for ref in listed)


def test_search_and_browse_name_yearbook_tables_alike(service: Service) -> None:
    searched = {item["ref"] for item in service.search("persentase penduduk miskin", region="Jatim")["items"]}
    browsed = {item["ref"] for item in service.browse("yearbook", "Jatim", "miskin")["items"]}
    assert searched & browsed


def test_empty_search_suggests_a_next_step(service: Service) -> None:
    found = service.search("zzqxv qqwxz", region="Makassar")
    assert found["items"] == []
    assert found["total"] == 0
    assert "Try fewer" in str(found["next_step"])


@pytest.mark.parametrize(
    ("query", "advice"), [("KBLI zzqxv", "Do not list"), ("sensus zzqxv", "topic census")]
)
def test_search_says_what_it_does_not_cover(service: Service, query: str, advice: str) -> None:
    assert any(advice in warning for warning in service.search(query, region="Makassar")["warnings"])


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("Jatim", "3500"),
        ("Provinsi Jawa Timur", "3500"),
        ("Indonesia", "0000"),
        ("3573", "3573"),
        ("35", "3500"),
        ("3500000", "3500"),
        ("Kota Malang", "3573"),
        ("Kab. Malang", "3507"),
        ("DKI", "3100"),
        ("Lampung Timur", "1804"),
        ("Kota Batam", "2171"),
        ("Tanjungpinang", "2172"),
        ("Kep. Riau", "2100"),
        ("Kepulauan Riau", "2100"),
        ("Kota Administrasi Jakarta Selatan", "3171"),
        ("NAD", "1100"),
    ],
)
def test_region_names_and_codes(service: Service, text: str, code: str) -> None:
    assert regions.resolve(service.client, text).code == code


def test_every_full_name_leads_back_to_its_region(service: Service) -> None:
    listed = regions.all_regions(service.client)
    assert len(listed) > 540
    assert [r for r in listed if regions.resolve(service.client, r.full_name) != r] == []


def test_part_of_a_word_is_not_a_region(service: Service) -> None:
    with pytest.raises(BpsError, match="no region 'anado'"):
        regions.resolve(service.client, "anado")


def test_shared_region_names_are_not_guessed(service: Service) -> None:
    with pytest.raises(BpsError, match=r"Kabupaten Malang \(3507\); Kota Malang \(3573\)"):
        regions.resolve(service.client, "Malang")
    with pytest.raises(BpsError, match="no region 'Atlantis'"):
        regions.resolve(service.client, "Atlantis")


def test_a_province_that_shares_its_name_with_a_city_is_named(service: Service) -> None:
    assert regions.shared_name(service.client, "Jambi") == [
        "'Jambi' was taken as Provinsi Jambi. If Kota Jambi is meant, ask again with that full name."
    ]
    for text in ("Provinsi Jambi", "Kota Jambi", "1500", "Jawa Timur", "Indonesia", "all"):
        assert regions.shared_name(service.client, text) == []
    with pytest.raises(BpsError, match="Similar names: Kota Manado"):
        regions.resolve(service.client, "Mana")


def test_a_place_or_a_year_does_not_hide_a_concept(service: Service) -> None:
    for text, subject in (
        ("persentase penduduk miskin Jawa Timur", "persentase penduduk miskin"),
        ("inflasi di DI Yogyakarta 2025", "inflasi"),
        ("IPM Kota Bandung menurut kabupaten tanah datar", "IPM"),
        ("produksi Batu Bara", "produksi Batu Bara"),
        ("pendapatan nasional Indonesia", "pendapatan nasional"),
    ):
        assert regions.without_place(service.client, text) == subject
    named = service.lookup("concept", "persentase penduduk miskin Jawa Timur")
    assert named == service.lookup("concept", "persentase penduduk miskin")
    assert named["warnings"] == []


def test_countries_are_found_by_their_everyday_names(service: Service) -> None:
    assert [item["title"] for item in service.lookup("country", "Cina")["items"]] == ["TIONGKOK"]
    congo = service.lookup("country", "Kongo")
    assert len(congo["items"]) == 1 and "two countries of this name" in congo["warnings"][0]


def test_table_addresses_work_as_refs(service: Service) -> None:
    address = "https://jatim.bps.go.id/id/statistics-table/2/NDk3IzI=/persentase-penduduk-miskin.html"
    assert str(refs.parse(address, service.client)) == "var:3500:497"
    yearbook = service.describe("simdasi:3500:dmhsbUpvaVJRT1lrd1M5S1ljOXp0UT09")["source"]
    assert str(refs.parse(yearbook["page_url"], service.client)) == yearbook["ref"]


def test_browse_topics(service: Service) -> None:
    subjects = service.browse("subjects", "Jatim")
    assert any(item["title"] == "Tenaga Kerja" for item in subjects["items"])
    tables = service.browse("tables", "Jatim", "520")
    assert tables["items"]
    assert tables["truncated"]
    assert service.browse("tables", "Jatim", "tenaga kerja") == tables
    with pytest.raises(BpsError, match="no subject 'Kerja'"):
        service.browse("tables", "Jatim", "Kerja")
    assert {str(item["ref"]).split(":")[0] for item in tables["items"]} <= {"var", "static", "simdasi"}
    assert any("sp2020" in item["detail"] for item in service.browse("census")["items"])
    assert service.browse("census", within="sp2020")["items"][0]["ref"] == "census:sp2020:1"
    assert len(service.browse("sdgs")["items"]) == 17
    assert service.browse("press_releases", "Jatim", year=2026)["items"][0]["ref"].startswith("brs:3500:")  # type: ignore[union-attr]


def test_every_sdgs_dataset_of_a_goal_is_listed_once(service: Service) -> None:
    goal = service.browse("sdgs", within="1")
    assert len({item["ref"] for item in goal["items"]}) == goal["total"] == 29
    assert not goal["truncated"]


def test_abbreviations_are_spelled_out(service: Service) -> None:
    result = service.search("laju pertumbuhan PDRB")
    assert any("Atas Dasar Harga Konstan 2010" in str(item["title"]) for item in result["items"])
    assert result["warnings"] == [
        "Nothing matched 'laju pertumbuhan PDRB', so these are the results for "
        "'laju pertumbuhan Produk Domestik Regional Bruto'."
    ]
    assert "Indeks Pembangunan Manusia" in service.search("IPM")["warnings"][0]


def test_new_provinces_use_the_refs_of_their_former_office(service: Service) -> None:
    for topic in ("publications", "tables"):
        refs = [str(item["ref"]) for item in service.browse(topic, "Papua Barat Daya")["items"]]
        assert refs
        assert {ref.split(":")[1] for ref in refs} == {"9100"}


def test_code_lookups(service: Service) -> None:
    chapters = [item["detail"] for item in service.lookup("hs", "09")["items"]]
    assert chapters == ["code 09 | HS2022"]
    coffee = [str(item["detail"]) for item in service.lookup("hs", "coffee")["items"]]
    assert "code 09011190 | HS2022" in coffee
    assert all(detail.endswith("HS2022") for detail in coffee)
    assert service.lookup("country", "timor")["items"]
    assert service.lookup("port", "gresik")["items"]
    assert len(service.lookup("region", "malang")["items"]) == 2


def test_document_hides_the_temporary_link_unless_asked(service: Service) -> None:
    ref = str(service.browse("publications", "Jatim", "kemiskinan")["items"][0]["ref"])
    document = service.document(ref)
    assert document["download_url"] is None
    assert document["source"]["page_url"].startswith("https://jatim.bps.go.id/id/publication/")
    assert "download.php" not in document["source"]["citation"]
    opened = service.document(ref, with_download=True)
    assert "download.php" in str(opened["download_url"])
    assert any("Never cite" in warning for warning in opened["warnings"])


def test_documents_are_cited_by_their_kind(service: Service) -> None:
    ref = str(service.browse("publications", "Jatim", "kemiskinan")["items"][0]["ref"])
    assert "(Katalog " in service.document(ref)["source"]["citation"]
    news = service.document("news:3500:863")["source"]["citation"]
    assert "Diakses" not in news
    assert news.startswith("Badan Pusat Statistik Provinsi Jawa Timur. (20")


def test_missing_document(service: Service) -> None:
    with pytest.raises(BpsError, match="no record"):
        service.document("brs:0000:99999999")


def test_a_search_without_results_lists_similar_titles(service: Service) -> None:
    result = service.search("persentase warga miskin", region="Makassar")
    assert result["items"][0]["title"] == "Persentase Penduduk Miskin Kota Makassar (Persen)"
    assert "Possibly none fits" in result["warnings"][0]
    assert not result["truncated"]


def test_everyday_words_lead_to_the_tables_of_a_note(
    service: Service, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = [
        {"id": "OTgjMg==", "title": "Gini Ratio Menurut Provinsi dan Daerah", "subject": "Kemiskinan"},
        {"id": "MSMy", "title": "Inflasi Bulanan", "subject": "Harga"},
    ]
    listed = Page(rows, 1, 1, 2, Reply({}, "", 0.0, False))
    national = regions.resolve(service.client, "Indonesia")
    monkeypatch.setattr(service.client, "pages", lambda *_, **__: listed)
    found = catalog._similar(service.client, "ketimpangan pendapatan", national)
    assert [item["ref"] for item in found] == ["var:0000:98"]


def test_a_search_for_documents_without_results_is_shortened(service: Service) -> None:
    result = service.search("kemiskinan zzqxv", kind="press_release")
    assert result["items"]
    assert "results for 'kemiskinan'" in result["warnings"][0]


def test_regional_publications_are_found(service: Service) -> None:
    result = service.search("kemiskinan", kind="publication", region="Jatim")
    assert result["total"] > 30
    assert all(item["ref"].startswith("pub:3500:") for item in result["items"] if item["ref"])


def test_ports_are_listed_once_and_by_province(service: Service) -> None:
    assert [item["title"] for item in service.lookup("port", "arosbaya")["items"]] == ["AROSBAYA"]
    ports = service.lookup("port", "Jawa Timur")["items"]
    assert "GRESIK" in {port["title"] for port in ports}
    assert len({port["detail"] for port in ports}) == len(ports) > 10


def test_a_region_in_a_national_search_is_pointed_to_its_own_website(service: Service) -> None:
    found = service.search("gini ratio Jatim")
    assert found["items"]
    assert any("region 'Jatim'" in warning for warning in found["warnings"])
    assert "its own website often has newer" in str(service.search("stunting")["next_step"])


def test_headline_indicators_lead_to_their_tables(service: Service) -> None:
    listed = service.browse("indicators", "Jatim")
    first = listed["items"][0]
    assert str(first["ref"]).startswith("var:3500:")
    assert first["detail"].startswith("0.07 Persen | ")
    with pytest.raises(BpsError, match="only for Indonesia and the provinces"):
        service.browse("indicators", "3573")


def test_infographics_and_news_have_public_addresses(service: Service) -> None:
    listed = service.browse("infographics", "Jatim", "kemiskinan")
    assert listed["items"][0]["url"] == "https://jatim.bps.go.id/id/infographic?id=566"
    news = service.browse("news", "Jatim", "sensus")["items"][0]["ref"]
    assert service.document(str(news))["source"]["page_url"].startswith("https://jatim.bps.go.id/id/news/")

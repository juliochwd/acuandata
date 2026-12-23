"""Figures that were first read on public BPS pages, without this program, and then asked from it.

The pages were opened on 2026-12-23. docs/pengujian.md lists them.
"""

import pytest

from bps_core.dataset import Selection
from bps_core.service import Service

JABAR = ("Jawa Barat",)


def by_year(service: Service, ref: str, selection: Selection) -> dict[object, object]:
    result = service.data(ref, selection, limit=1000)
    year = result["columns"].index("year")
    return {row[year]: row[-1] for row in result["rows"]}


def test_poverty_rate_of_jawa_barat_in_march(service: Service) -> None:
    published = [8.71, 7.45, 6.91, 7.88, 8.40, 8.06, 7.62, 7.46, 7.02]
    found = by_year(
        service,
        "var:0000:192",
        Selection(2017, 2025, rows=JABAR, categories=("Jumlah",), periods=("Semester 1 (Maret)",)),
    )
    assert found == dict(zip(range(2017, 2026), published))


def test_poverty_rate_of_two_neighbours_with_similar_names(service: Service) -> None:
    result = service.data("var:0000:621", Selection(2026, 2026, rows=("Kota Bogor", "Bogor")))
    assert [(row[1], row[2], row[-1]) for row in result["rows"]] == [
        ("Bogor", 2026, 5.77),
        ("Kota Bogor", 2026, 5.41),
    ]


@pytest.mark.parametrize(
    ("area", "published"),
    [("Jawa Barat", (73.63, 74.24, 74.92, 75.90)), ("Indonesia", (73.77, 74.39, 75.02, 75.90))],
)
def test_human_development_index(service: Service, area: str, published: tuple[float, ...]) -> None:
    found = by_year(service, "var:0000:2207", Selection(2022, 2025, rows=(area,)))
    assert tuple(found.values()) == published


def test_economic_growth_of_jawa_barat_with_its_status(service: Service) -> None:
    ref = "simdasi:0000:ZzBrcmpMbnAyV1RzRG1EaDNvZ3VIZz09"
    assert by_year(service, ref, Selection(2022, 2025, rows=JABAR)) == {
        2022: 5.45,
        2023: 5.0,
        2024: 4.95,
        2025: 5.32,
    }
    flags = service.data(ref, Selection(2022, 2025, rows=JABAR))["flags"]
    assert [(flag["row"][:4], flag["meaning"]) for flag in flags] == [
        ("2024", "Angka sementara"),
        ("2025", "Angka sangat sementara"),
    ]


def test_population_of_jawa_barat_in_the_2020_census(service: Service) -> None:
    result = service.data("census:sp2020:1", Selection(rows=JABAR, area="Jawa Barat"), limit=1000)
    own = {str(row[-1]) for row in result["rows"] if row[1] == "JAWA BARAT"}
    assert own == {"23765277", "24508885", "48274162"}


def test_coffee_exports_of_2024(service: Service) -> None:
    """The public table gives 1 624 121.5 thousand US$ and 312 900.6 tonnes: unroasted coffee, HS 0901.1."""
    result = service.trade("export", ["09011"], Selection(2024, 2024))
    _, value, weight, _ = result["rows"][0]
    assert round(float(value or 0) / 1000, 1) == 1624121.5
    assert round(float(weight or 0) / 1000, 1) == 312900.6

"""The four files of a saved dataset."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pytest

from bps_core import export
from bps_core.dataset import Selection
from bps_core.errors import BpsError
from bps_core.models import SaveResult
from bps_core.provenance import document_ris
from bps_core.service import Service
from bps_core.workbook import Sheet, workbook

POVERTY = "var:0000:621"
_X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


@pytest.fixture(autouse=True)
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv(export.FOLDER_VARIABLE, str(tmp_path))
    return tmp_path


def cells(data: bytes, sheet: int = 1) -> list[dict[str, str | float]]:
    """Every row of a sheet as a mapping from the letter of the column to the value."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        tree = ElementTree.fromstring(archive.read(f"xl/worksheets/sheet{sheet}.xml"))  # noqa: S314
    return [
        {
            str(cell.get("r")).rstrip("0123456789"): "".join(cell.itertext())
            if cell.get("t") == "inlineStr"
            else float("".join(cell.itertext()))
            for cell in row
        }
        for row in tree.iter(f"{_X}row")
    ]


def saved(service: Service, name: str = "miskin", **wanted: str | tuple[str, ...] | int) -> SaveResult:
    return service.save(POVERTY, Selection(**wanted), name)  # type: ignore[arg-type]


def test_every_file_holds_the_same_figures(service: Service) -> None:
    result = saved(service, level="regency_or_city", sort="highest")
    table = Path(result["data_file"]).read_bytes()
    assert hashlib.sha256(table).hexdigest() == result["sha256"]
    rows = list(csv.reader(io.StringIO(table.decode())))
    assert rows[1] == ["9606", "Intan Jaya", "2026", "43.74"]
    sheet = cells(Path(result["excel_file"]).read_bytes())
    assert len(sheet) == len(rows) == 515
    # The code stays text, so that no zero in front is lost. The figure is a number.
    assert sheet[1] == {"A": "9606", "B": "Intan Jaya", "C": 2026.0, "D": 43.74}
    assert [row["D"] for row in sheet[1:]] == [float(row[3]) for row in rows[1:]]
    record = json.loads(Path(result["source_file"]).read_text(encoding="utf-8"))
    assert record["selection"] == {"language": "id", "level": "regency_or_city", "sort": "highest"}


def test_the_workbook_carries_notes_and_source(service: Service) -> None:
    result = saved(service)
    data = Path(result["excel_file"]).read_bytes()
    notes = [(row["A"], row["B"]) for row in cells(data, 2)]
    assert notes[0] == ("Jenis", "Isi")
    assert [text for kind, text in notes if kind == "Peringatan"] == result["warnings"]
    source = {row["A"]: row["B"] for row in cells(data, 3)}
    assert source["Sitasi"] == result["source"]["citation"]
    assert source["Alamat"] == result["source"]["page_url"] and source["Satuan"] == "Persen"
    assert "bukan produk resmi BPS" in str(source["Keterangan"])
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert 'formatCode="#,##0.00"' in archive.read("xl/styles.xml").decode()


def test_the_citation_can_be_imported(service: Service) -> None:
    result = saved(service)
    lines = Path(result["citation_file"]).read_bytes().decode().split("\r\n")
    assert lines[:4] == [
        "TY  - ELEC",
        "AU  - Badan Pusat Statistik,",
        "PY  - 2026",
        "TI  - Persentase Penduduk Miskin (P0) Menurut Kabupaten/Kota",
    ]
    assert f"UR  - {result['source']['page_url']}" in lines
    accessed = result["source"]["accessed_at"][:10].replace("-", "/")
    assert f"Y2  - {accessed}/" in lines
    assert lines[-2:] == ["ER  - ", ""]


def test_a_document_is_cited_as_a_report() -> None:
    entry = document_ris(
        "BPS Provinsi Contoh",
        "Profil\nKemiskinan",
        "2026-01-15",
        "https://example.bps.go.id/a",
        kind="brs",
        catalog=None,
    )
    assert entry.split("\r\n") == [
        "TY  - RPRT",
        "AU  - BPS Provinsi Contoh,",
        "PY  - 2026",
        "DA  - 2026/01/15/",
        "TI  - Profil Kemiskinan",
        "M3  - Berita resmi statistik",
        "PB  - BPS Provinsi Contoh",
        "UR  - https://example.bps.go.id/a",
        "LA  - id",
        "ER  - ",
        "",
    ]


def test_no_file_is_replaced_and_none_is_left_behind(service: Service, folder: Path) -> None:
    (folder / "miskin.xlsx").write_text("mine")
    with pytest.raises(BpsError, match=r"miskin\.xlsx already exists and is not replaced"):
        saved(service, "miskin.csv")
    assert [file.name for file in folder.iterdir()] == ["miskin.xlsx"]
    assert (folder / "miskin.xlsx").read_text() == "mine"


@pytest.mark.parametrize("name", ["CON", "nul.csv", "lpt1", "aux.2026"])
def test_names_that_windows_reserves_are_refused(service: Service, folder: Path, name: str) -> None:
    with pytest.raises(BpsError, match="Windows does not allow"):
        saved(service, name)
    assert not list(folder.iterdir())


def test_texts_that_would_damage_a_workbook_are_repaired() -> None:
    sheet = Sheet("A & B", [("kolom", "x"), ("a\x00<b> & 'c'", "=1+1"), (None, "y" * 40_000)], (10, 10))
    data = workbook([sheet])
    rows = cells(data)
    assert rows[1] == {"A": "a<b> & 'c'", "B": "=1+1"}  # Text, not a formula.
    assert "A" not in rows[2] and len(str(rows[2]["B"])) < 32_767
    wide = workbook([Sheet("Lebar", [[str(number) for number in range(28)]], [10] * 28)])
    assert list(cells(wide)[0])[24:] == ["Y", "Z", "AA", "AB"]


@pytest.mark.parametrize("text", ["=1+1", "+1", "@x"])
def test_text_that_excel_would_run_is_saved_as_text(text: str) -> None:
    assert export._csv_cell(text) == "'" + text


@pytest.mark.parametrize("cell", ["-", "- Padi", "Jawa Timur", -9.5, 2025])
def test_labels_and_figures_reach_the_csv_file_unchanged(cell: str | float) -> None:
    assert export._csv_cell(cell) == cell

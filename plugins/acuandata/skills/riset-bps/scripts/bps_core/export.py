"""Writing a dataset to disk together with the record of where it came from."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
from pathlib import Path

from . import ATTRIBUTION, __version__
from .dataset import Dataset, Selection
from .errors import BpsError
from .models import Cell, SaveResult
from .provenance import table_ris
from .workbook import Sheet, workbook

FOLDER_VARIABLE = "ACUANDATA_OUTPUT_DIR"


def output_folder(folder: str | None) -> Path:
    """The folder to write to. A configured folder is a boundary, otherwise the home folder is."""
    configured = os.environ.get(FOLDER_VARIABLE, "").strip()
    if configured.startswith("${"):
        configured = ""
    boundary = Path(configured).expanduser().resolve() if configured else Path.home().resolve()
    chosen = (
        Path(folder).expanduser()
        if folder
        else (boundary if configured else Path.home() / "Documents" / "AcuanData")
    )
    target = (chosen if chosen.is_absolute() else boundary / chosen).resolve()
    if target != boundary and boundary not in target.parents:
        raise BpsError(
            "invalid_folder",
            f"{target} is outside {boundary}.",
            "Choose a folder inside it, or leave the folder empty to use the default.",
        )
    if any(part.startswith(".") for part in target.relative_to(boundary).parts):
        raise BpsError(
            "invalid_folder",
            f"{target} is a hidden folder, where programs keep their settings.",
            "Choose an ordinary folder, or leave the folder empty to use the default.",
        )
    return target


def _csv(dataset: Dataset) -> str:
    text = io.StringIO()
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(dataset.columns)
    writer.writerows([_csv_cell(cell) for cell in row] for row in dataset.rows)
    return text.getvalue()


def _csv_cell(cell: Cell) -> Cell:
    """Excel runs text that starts with one of these signs as a formula. No label of BPS does."""
    if isinstance(cell, str) and cell.startswith(("=", "+", "@", "\t", "\r")):
        return "'" + cell
    return "" if cell is None else cell


def _file_stem(name: str) -> str:
    stem = re.sub(r"\.(csv|xlsx)$", "", name.strip(), flags=re.IGNORECASE)
    stem = re.sub(r"[^\w.-]+", "_", stem).strip("._")[:100]
    if not stem:
        raise BpsError(
            "invalid_name", "The file name is empty.", "Give a short name such as kemiskinan_jatim."
        )
    if re.fullmatch(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", stem, re.IGNORECASE):
        raise BpsError(
            "invalid_name",
            f"Windows does not allow files called {stem}.",
            "Give a name such as kemiskinan_jatim.",
        )
    return stem


def _workbook(dataset: Dataset) -> bytes:
    """Three sheets: the figures, what has to be known about them, and where they come from."""
    source = dataset.source
    notes: list[tuple[str, str]] = [
        *([("Definisi", dataset.definition)] if dataset.definition else []),
        *(("Catatan BPS", note) for note in dataset.notes),
        *(
            ("Tanda BPS", f"{flag['mark']} = {flag['meaning']} | {flag['row']} | {flag['column']}")
            for flag in dataset.flags
        ),
        *(("Tanpa angka", period) for period in dataset.empty),
        *(("Peringatan", warning) for warning in dataset.warnings),
    ]
    facts = [
        ("Sitasi", source["citation"]),
        ("Judul", source["title"]),
        ("Penerbit", source["publisher"]),
        ("Wilayah", source["region"]),
        ("Periode", source["period"]),
        ("Satuan", source["unit"] or "tidak dinyatakan BPS untuk seluruh tabel"),
        ("Survei atau sumber", source["survey"]),
        ("Alamat", source["page_url"]),
        ("Diperbarui BPS", source["last_updated"]),
        ("Diakses", source["accessed_at"]),
        ("Ref AcuanData", source["ref"]),
        ("Atribusi", ATTRIBUTION),
        ("Keterangan", f"Dibuat dengan AcuanData {__version__}. Berkas ini bukan produk resmi BPS."),
    ]
    figures = [place for place, name in enumerate(dataset.columns) if name in dataset.measures]
    values = [row[place] for row in dataset.rows for place in figures]
    decimals = dataset.decimals
    if decimals is None or any(isinstance(v, float) and round(v, decimals) != v for v in values):
        decimals = None
    seen: list[list[Cell]] = [[*dataset.columns], *dataset.rows[:1000]]
    widths = [
        min(max(10, *(len(str(row[place])) + 2 for row in seen if row[place] is not None)), 45)
        for place in range(len(dataset.columns))
    ]
    return workbook(
        [
            Sheet("Data", [dataset.columns, *dataset.rows], widths, frozenset(figures)),
            Sheet("Catatan", [("Jenis", "Isi"), *notes], (18, 110), wrap=True),
            Sheet("Sumber", [("Hal", "Isi"), *(fact for fact in facts if fact[1])], (22, 110), wrap=True),
        ],
        decimals,
    )


def save(dataset: Dataset, selection: Selection, name: str, folder: str | None = None) -> SaveResult:
    """Write `<name>` as .csv, .xlsx, .ris and .source.json. Existing files are never replaced."""
    target = output_folder(folder)
    stem = _file_stem(name)
    paths = {kind: target / f"{stem}.{kind}" for kind in ("csv", "xlsx", "ris", "source.json")}
    table = _csv(dataset).encode()
    digest = hashlib.sha256(table).hexdigest()
    record = {
        "attribution": ATTRIBUTION,
        "statement": "Source data from BPS. This file is not an official BPS product.",
        "tool": f"acuandata {__version__}",
        "data_file": paths["csv"].name,
        "sha256": digest,
        "selection": {name: value for name, value in vars(selection).items() if value},
        "columns": dataset.columns,
        "rows": len(dataset.rows),
        "definition": dataset.definition,
        "decimals": dataset.decimals,
        "empty": dataset.empty,
        "flags": dataset.flags,
        "notes": dataset.notes,
        "warnings": dataset.warnings,
        "source": dataset.source,
    }
    contents = {
        "csv": table,
        "xlsx": _workbook(dataset),
        "ris": table_ris(dataset.source).encode(),
        "source.json": json.dumps(record, ensure_ascii=False, indent=2).encode(),
    }
    try:
        target.mkdir(parents=True, exist_ok=True)
        for path in paths.values():
            if path.exists():
                raise FileExistsError(path)
        for kind, path in paths.items():
            with path.open("xb") as file:
                file.write(contents[kind])
    except FileExistsError as error:
        raise BpsError(
            "file_exists",
            f"{error.args[0] if error.args else stem} already exists and is not replaced.",
            "Choose another name.",
        ) from None
    except OSError as error:
        raise BpsError(
            "write_failed", f"Could not write to {target} ({error.strerror}).", "Choose another folder."
        ) from None
    return {
        "data_file": str(paths["csv"]),
        "excel_file": str(paths["xlsx"]),
        "citation_file": str(paths["ris"]),
        "source_file": str(paths["source.json"]),
        "rows": len(dataset.rows),
        "sha256": digest,
        "columns": dataset.columns,
        "warnings": dataset.warnings,
        "source": dataset.source,
    }

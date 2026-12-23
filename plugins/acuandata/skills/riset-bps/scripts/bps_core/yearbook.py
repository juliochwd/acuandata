"""Yearbook tables ("Daerah Dalam Angka", called SIMDASI in the WebAPI). One request returns one year."""

from __future__ import annotations

import html
import re
from typing import Any

from .client import DAY, HOUR, BpsClient, Reply, segment
from .dataset import (
    Dataset,
    Selection,
    choose,
    choose_years,
    description,
    dimension,
    is_total,
    merge_flags,
    namesakes,
    over_total,
    signals,
    stale_warning,
    total_warning,
    years_text,
)
from .errors import BpsError
from .models import Cell, Column, DescribeResult, Flag, Source
from .provenance import source
from .ranking import at_level, by_code
from .refs import Ref, page_url
from .regions import Region, resolve
from .text import indonesian_number, label, lines, paragraphs, plain

_BASE = "/v1/api/interoperabilitas/datasource/simdasi/id"
_YEARS_BACK = 3


def tables(client: BpsClient, region: Region) -> list[dict[str, Any]]:
    """All yearbook tables of a region, with the years each one is available."""
    items = client.page(f"{_BASE}/23/wilayah/{region.mfd}", ttl=DAY)
    data = items.reply.data.get("data")
    # This service puts an object with its own `data` where other lists have the items.
    if isinstance(data, list) and len(data) > 1 and isinstance(data[1], dict):
        return list(data[1].get("data") or [])
    return []


def _entry(client: BpsClient, ref: Ref, region: Region) -> dict[str, Any]:
    for table in tables(client, region):
        if table.get("id_tabel") == ref.id:
            return table
    raise BpsError(
        "not_found",
        f"{region.full_name} has no yearbook table {ref.id}.",
        "Browse the tables of this region again and use one of the returned refs.",
    )


def _year(client: BpsClient, ref: Ref, region: Region, year: int) -> tuple[dict[str, Any], Reply]:
    path = f"{_BASE}/25/wilayah/{region.mfd}/tahun/{year}/id_tabel/{segment(ref.id)}"
    reply = client.get(path, ttl=HOUR)
    data = reply.data.get("data")
    table = data[1] if isinstance(data, list) and len(data) > 1 and isinstance(data[1], dict) else {}
    # The outer envelope says OK even when the table does not exist; the inner status is the real one.
    if table.get("status") != 200:
        raise BpsError(
            "no_data",
            f"BPS has no yearbook table {ref.id} for {region.full_name} in {year}.",
            "Choose another year from the table description.",
        )
    return table, reply


def _years(entry: dict[str, Any]) -> list[int]:
    return [int(year) for year in entry.get("ketersediaan_tahun") or [] if str(year).isdigit()]


def _columns(table: dict[str, Any], language: str) -> dict[str, tuple[str, str | None, int | None]]:
    """Column code to name, unit and declared decimals."""
    english = "_en" if language == "en" else ""
    found = {}
    for code, column in (table.get("kolom") or {}).items():
        name = plain(column.get("nama_variabel" + english)) or plain(column.get("nama_variabel")) or code
        unit = plain(column.get("satuan" + english)) or plain(column.get("satuan"))
        # "ribu" beside "ekor" means that the figures count thousands.
        scale = plain(column.get("unit_multiplier_desc"))
        unit = " ".join(part for part in (scale, unit) if part)
        found[code] = (name, unit or None, column.get("angka_desimal_dibelakang_koma"))
    return found


def _definition(table: dict[str, Any], code: str) -> str:
    return paragraphs((table.get("kolom") or {}).get(code, {}).get("metadata_konsep_definisi"))


def _column_gaps(units: dict[str, str | None], definitions: dict[str, str]) -> list[str]:
    """Which columns BPS leaves without a unit or a definition, so that nobody fills them in from memory."""
    found = []
    for what, known in (("unit", units), ("definition", definitions)):
        missing = [name for name in units if not known.get(name)]
        if missing:
            names = "any column" if len(missing) == len(units) else "; ".join(missing[:8])
            more = f" and {len(missing) - 8} more" if names != "any column" and len(missing) > 8 else ""
            found.append(
                f"BPS sends no {what} for {names}{more}. Do not fill it in from memory; look in the "
                "title, the notes or the printed yearbook, or say that BPS does not state it."
            )
    return found


def _cell(row: dict[str, Any], code: str) -> tuple[str, str]:
    """Displayed text and mark of one cell."""
    variables = row.get("variables")
    entry = variables.get(code) if isinstance(variables, dict) else None
    if isinstance(entry, dict):
        shown = plain(entry.get("value_raw") if entry.get("value_raw") is not None else entry.get("value"))
        return shown, plain(entry.get("value_code"))
    # Missing cells sit beside `variables`, usually as "...".
    return plain(row.get(code)), ""


def _source(
    ref: Ref,
    region: Region,
    entry: dict[str, Any],
    table: dict[str, Any],
    replies: list[Reply],
    years: list[int],
    title: str,
    shown: int,
) -> Source:
    return source(
        replies,
        ref=str(ref),
        title=title,
        publisher=region.publisher,
        region=plain(table.get("wilayah")) or region.full_name,
        period=", ".join(years_text(years)),
        unit=None,
        survey=paragraphs(table.get("sumber")),
        page_url=page_url(ref, region, title, year=shown),
        last_updated=entry.get("latest_update") or table.get("table_created"),
    )


def _title(entry: dict[str, Any], language: str) -> str:
    return plain(entry.get("judul_en") if language == "en" else entry.get("judul")) or plain(
        entry.get("judul")
    )


def get(client: BpsClient, ref: Ref, selection: Selection) -> Dataset:
    region = resolve(client, ref.region)
    entry = _entry(client, ref, region)
    years, warnings = choose_years(_years(entry), selection)
    latest_only = selection.start_year is None and selection.end_year is None
    if latest_only:
        years, answers = _latest(client, ref, region, _years(entry), warnings)
    else:
        answers = [(year, *_year(client, ref, region, year)) for year in years]
    filled = [answer for answer in answers if _has_figures(answer[1])]
    empty = [str(year) for year, table, _ in answers if not _has_figures(table)]

    names: dict[str, tuple[str, str | None]] = {}
    seen: dict[str, set[int]] = {}
    for year, table, _ in answers:
        for name, unit, _ in _columns(table, selection.language).values():
            names.setdefault(name, (name, unit))
            seen.setdefault(name, set()).add(year)
            if names[name][1] != unit:
                warnings.append(
                    f"Column '{name}' has the unit {names[name][1]} in one year and {unit} in {year}."
                )
    headers = {
        name: f"{name} [{unit}]" if unit and unit not in name else name for name, unit in names.values()
    }
    wanted = choose(list(headers.items()), selection.categories, "column", warnings)
    kept = [name for name in names if wanted is None or name in wanted]
    for name in kept:
        if len(seen[name]) < len(years):
            warnings.append(f"Column '{name}' exists only in {', '.join(years_text(seen[name]))}.")

    cells: list[list[Cell]] = []
    flags: list[Flag] = []
    notes: list[str] = []
    unread = 0
    first = answers[0][1]
    labels = [
        (label(row.get("label"), selection.language)) for _, table, _ in answers for row in table["data"]
    ]
    chosen = choose([(name, name) for name in dict.fromkeys(labels)], selection.rows, "row", warnings)
    levels = by_code(str(row.get("kode_wilayah")) for _, table, _ in answers for row in table["data"])
    of_level = at_level(None, levels, selection.level)
    for year, table, _ in answers:
        columns = _columns(table, selection.language)
        marks = {html.unescape(str(k)): plain(v) for k, v in (table.get("keterangan_data") or {}).items()}
        by_name = {name: (code, decimals) for code, (name, _, decimals) in columns.items()}
        notes += [note for note in lines(table.get("catatan")) if note not in notes]
        for row in table.get("data") or []:
            name = label(row.get("label"), selection.language)
            region_code = str(row.get("kode_wilayah") or "")
            if (chosen is not None and name not in chosen) or (
                of_level is not None and region_code not in of_level
            ):
                continue
            values: list[Cell] = []
            for column in kept:
                if column not in by_name:
                    values.append(None)
                    continue
                code, decimals = by_name[column]
                shown, mark = _cell(row, code)
                number = indonesian_number(shown, decimals)
                values.append(number)
                mark = mark or ("" if number is not None else shown)
                if mark:
                    known = marks.get(mark) or marks.get(shown)
                    unread += known is None
                    flags.append(
                        {
                            "row": f"{year} {name}",
                            "column": column,
                            "mark": mark,
                            "meaning": known
                            or "not explained by BPS, value left empty if it is not a number",
                        }
                    )
            cells.append([region_code, name, year, *values])
    if unread:
        warnings.append(f"{unread} cells hold text that BPS does not explain. See flags.")

    row_name = label(first.get("lingkup"), selection.language) or "row"
    units = {name: names[name][1] for name in kept}
    title = _title(entry, selection.language)
    flags = merge_flags(flags, len(cells), len(kept))
    # The page of an empty year shows nothing, so the link and the definitions come from one with figures.
    newest_year, newest, _ = (filled or answers)[-1]
    codes = {name: code for code, (name, _, _) in _columns(newest, selection.language).items()}
    definitions = {name: text for name in kept if (text := _definition(newest, codes.get(name, "")))}
    return Dataset(
        title=title,
        definition="\n".join(f"{name}: {text}" for name, text in definitions.items()) or None,
        columns=["code", row_name, "year", *(headers[name] for name in kept)],
        rows=cells,
        empty=empty,
        flags=flags,
        notes=notes,
        warnings=warnings
        + [text for year, table, _ in answers for text in _shift_warning(table, year)]
        + [
            warning
            for year, table, _ in answers
            for column, row, warning in _too_large(table, year, region, selection.language)
            if column in kept and (chosen is None or row in chosen)
        ]
        + (namesakes(((str(row[0]), str(row[1])) for row in cells), levels) if chosen else [])
        + stale_warning(years[-1] if latest_only else max(_years(entry)), answers[-1][2].fetched_at)
        + _column_gaps(units, definitions)
        + _pages_warning(years, newest_year)
        + signals([title, *(plain(table.get("judul_tabel")) for _, table, _ in answers), *notes])
        + _status_warning(flags),
        source=_source(
            ref,
            region,
            entry,
            newest,
            [reply for _, _, reply in answers],
            years,
            title,
            newest_year,
        ),
        measures=tuple(headers[name] for name in kept),
        levels=levels,
        totals=frozenset({region.mfd}),
    )


def _has_figures(table: dict[str, Any]) -> bool:
    return any(
        indonesian_number(_cell(row, code)[0], decimals) is not None
        for code, (_, _, decimals) in _columns(table, "id").items()
        for row in table.get("data") or []
    )


def _latest(
    client: BpsClient, ref: Ref, region: Region, listed: list[int], warnings: list[str]
) -> tuple[list[int], list[tuple[int, dict[str, Any], Reply]]]:
    """The newest year with figures. BPS opens the table of a year before its figures are in."""
    newest = sorted(set(listed), reverse=True)[:_YEARS_BACK]
    answers = []
    for year in newest:
        answers.append((year, *_year(client, ref, region, year)))
        if _has_figures(answers[-1][1]):
            break
    else:
        warnings.append(f"BPS lists {', '.join(years_text(newest))} without figures. Ask for earlier years.")
        return newest[:1], answers[:1]
    if year != newest[0]:
        warnings.append(f"BPS lists {newest[0]} without figures. {year} is the latest year with figures.")
    return [year], answers[-1:]


def _too_large(table: dict[str, Any], year: int, region: Region, language: str) -> list[tuple[str, str, str]]:
    """Column, row and warning for a figure above the total of its column, such as one not in thousands."""
    found = []
    for code, (column, _, decimals) in _columns(table, language).items():
        parts: dict[str, float] = {}
        totals = []
        for row in table.get("data") or []:
            name = label(row.get("label"), language)
            value = indonesian_number(_cell(row, code)[0], decimals)
            if value is None:
                continue
            if str(row.get("kode_wilayah")) == region.mfd or is_total(name):
                totals.append(value)
            else:
                parts[name] = value
        wrong = over_total(parts, totals[0]) if len(totals) == 1 else None
        if wrong:
            warning = total_warning(wrong, f"'{column}' of {year}", parts[wrong], totals[0])
            found.append((column, wrong, warning))
    return found


def _shift_warning(table: dict[str, Any], year: int) -> list[str]:
    """BPS sometimes files the figures of a year under the wrong columns: the total then stands elsewhere."""
    values: dict[str, list[float]] = {}
    for code, (name, _, decimals) in _columns(table, "id").items():
        numbers = [indonesian_number(_cell(row, code)[0], decimals) for row in table.get("data") or []]
        values[name] = [number for number in numbers if number is not None]
    totals = [name for name in values if re.search(r"\b(jumlah|total)$", name, re.IGNORECASE)]
    if not totals or any(values[name] for name in totals):
        return []
    return [
        f"The figures of {year} are probably under the wrong columns: '{totals[0]}' is empty, and '{name}' "
        "is 100 in every row. Compare them with the printed yearbook before using the columns of this year."
        for name, numbers in values.items()
        if len(numbers) > 2 and set(numbers) == {100}
    ]


def _pages_warning(years: list[int], shown: int) -> list[str]:
    if len(years) == 1:
        return []
    return [f"BPS has one page per year. The link shows {shown}; change year= in it for the other years."]


def _status_warning(flags: list[Flag]) -> list[str]:
    marks = {
        f"{flag['mark']} = {flag['meaning']}" for flag in flags if "sementara" in flag["meaning"].lower()
    }
    return (
        [f"Some figures are preliminary: {'; '.join(sorted(marks))}. State this when citing."]
        if marks
        else []
    )


def describe(client: BpsClient, ref: Ref, language: str) -> DescribeResult:
    region = resolve(client, ref.region)
    entry = _entry(client, ref, region)
    years = _years(entry)
    if not years:
        raise BpsError("no_data", "BPS lists no years for this table.", "Choose another table.")
    table, reply = _year(client, ref, region, max(years))
    columns: list[Column] = []
    for code, (name, unit, _) in _columns(table, language).items():
        definition = _definition(table, code)
        columns.append({"name": name, "unit": unit, "definition": definition[:600] or None})
    rows = [label(row.get("label"), language) for row in table.get("data") or []]
    title = _title(entry, language)
    notes = lines(table.get("catatan"))
    return description(
        title=title,
        kind="yearbook table (Daerah Dalam Angka)",
        years=years_text(years),
        dimensions=[dimension("rows: " + (label(table.get("lingkup"), language) or "row"), rows)],
        columns=columns,
        notes=notes,
        warnings=([] if _has_figures(table) else [f"BPS lists {max(years)}, but without figures so far."])
        + stale_warning(max(years), reply.fetched_at)
        + _column_gaps(
            {column["name"]: column["unit"] for column in columns},
            {column["name"]: column["definition"] or "" for column in columns},
        )
        + signals([title, plain(table.get("judul_tabel")), *notes]),
        next_step="Get figures with start_year and end_year; categories filters the columns.",
        source=_source(ref, region, entry, table, [reply], years, title, max(years)),
    )

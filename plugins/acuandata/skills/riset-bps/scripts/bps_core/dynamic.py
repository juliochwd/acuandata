"""Dynamic tables: one variable by region or item, category, year and period within the year."""

from __future__ import annotations

import math
import re
from collections import defaultdict
from dataclasses import dataclass
from statistics import median
from typing import Any

from .client import HOUR, BpsClient, Reply
from .dataset import (
    Dataset,
    Selection,
    choose,
    choose_years,
    description,
    dimension,
    gaps,
    is_total,
    month_warning,
    over_total,
    signals,
    stale_warning,
    total_warning,
    year_of,
    years_text,
)
from .errors import BpsError
from .models import Cell, DescribeResult, Source
from .provenance import source
from .ranking import at_level, by_label, mixed_warning, totals, unplaced
from .refs import Ref, page_url, table_ref
from .regions import resolve
from .text import lines, plain

# BPS refuses more periods than this in one request. The documentation does not mention the limit.
MAX_YEARS_PER_REQUEST = 3
# Figures of the same rows that differ this much from one year to the next are hardly in the same unit.
_CHANGE_OF_UNIT = 300
_INDONESIA = "9999"
_NO_CATEGORY = {"tidak ada", "none", "no category", "not available"}


@dataclass(frozen=True)
class _Value:
    order: tuple[int, int, int, int]
    row: str
    category: str
    year: str
    period: str
    value: int | float | None


@dataclass
class _Table:
    """The parts of one or more answers, joined."""

    title: str
    unit: str | None
    decimals: int | None
    row_name: str
    definition: str
    notes: list[str]
    updated: str | None
    related: list[dict[str, Any]]
    replies: list[Reply]
    rows: dict[str, str]
    categories: dict[str, str]
    years: dict[str, str]
    periods: dict[str, str]
    values: list[_Value]
    warnings: list[str]


def available(client: BpsClient, ref: Ref) -> dict[int, list[str]]:
    """Period ids of the variable by calendar year."""
    listed = client.pages(f"/v1/api/list/model/th/domain/{ref.region}/var/{ref.id}")
    found: dict[int, list[str]] = defaultdict(list)
    for row in listed.items:
        year = year_of(row["th"])
        if year is not None:
            found[year].append(str(row["th_id"]))
    if not found:
        raise BpsError(
            "not_found",
            f"BPS has no dynamic table {ref}.",
            "Search again and use a ref returned by the search.",
        )
    return dict(found)


def _fetch(client: BpsClient, ref: Ref, period_ids: list[str], language: str) -> _Table:
    table: _Table | None = None
    lang = "eng" if language == "en" else "ind"
    for start in range(0, len(period_ids), MAX_YEARS_PER_REQUEST):
        chunk = ";".join(period_ids[start : start + MAX_YEARS_PER_REQUEST])
        path = f"/v1/api/list/model/data/domain/{ref.region}/var/{ref.id}/th/{chunk}/lang/{lang}"
        part = _decode(client.get(path, ttl=HOUR), ref)
        table = part if table is None else _join(table, part)
    if table is None:
        raise BpsError("no_data", "No period was requested.", "Give a start_year and an end_year.")
    return table


def _decode(reply: Reply, ref: Ref) -> _Table:
    data = reply.data
    variable = (data.get("var") or [{}])[0]
    if not variable.get("label"):
        # BPS answers unknown variables with status OK and empty lists.
        raise BpsError("not_found", f"BPS returned no table for {ref}.", "Search again for the table.")
    rows = _labels(data.get("vervar"))
    categories = _labels(data.get("turvar"))
    years = _labels(data.get("tahun"))
    periods = _labels(data.get("turtahun"))
    content = data.get("datacontent") or {}
    values, warnings = _match(ref.id, rows, categories, years, periods, content)
    notes = lines(variable.get("note"))
    return _Table(
        title=plain(variable["label"]),
        unit=plain(variable.get("unit")) or None,
        decimals=variable.get("decimal"),
        row_name=plain(data.get("labelvervar")) or "item",
        definition=plain(variable.get("def")),
        notes=notes,
        updated=data.get("last_update"),
        related=data.get("related") or [],
        replies=[reply],
        rows=rows,
        categories=categories,
        years=years,
        periods=periods,
        values=values,
        warnings=warnings,
    )


def _labels(entries: Any) -> dict[str, str]:
    return {str(entry["val"]): plain(entry["label"]) for entry in entries or []}


def _match(
    variable: str,
    rows: dict[str, str],
    categories: dict[str, str],
    years: dict[str, str],
    periods: dict[str, str],
    content: dict[str, Any],
) -> tuple[list[_Value], list[str]]:
    """Give every value its labels.

    BPS joins the ids of row, variable, category, year and period into one key without separators. Cutting
    a key apart would be guesswork, so all keys the labels allow are built and looked up instead. A key that
    two combinations share is not used, and values no combination explains are reported.
    """
    owners: dict[str, list[tuple[str, str, str, str]]] = defaultdict(list)
    for row in rows:
        for category in categories:
            for year in years:
                for period in periods:
                    owners[f"{row}{variable}{category}{year}{period}"].append((row, category, year, period))
    position = [{code: index for index, code in enumerate(part)} for part in (rows, categories, periods)]
    values = []
    ambiguous = 0
    unreadable = 0
    for key, combinations in owners.items():
        raw = content.get(key)
        shared = len(combinations) > 1 and raw is not None
        ambiguous += shared
        number = raw if isinstance(raw, (int, float)) and not isinstance(raw, bool) else None
        unreadable += raw not in (None, "") and number is None
        for row, category, year, period in combinations:
            order = (position[0][row], position[1][category], year_of(years[year]) or 0, position[2][period])
            values.append(_Value(order, row, category, year, period, None if shared else number))
    warnings = []
    if ambiguous:
        warnings.append(
            f"{ambiguous} values are left empty because their BPS key fits more than one row. "
            "Read them on the public page."
        )
    if unreadable:
        warnings.append(f"{unreadable} values are left empty because BPS did not send them as numbers.")
    unexplained = len(content.keys() - owners.keys())
    if unexplained:
        warnings.append(
            f"BPS sent {unexplained} values whose key matches none of the labels. They are not shown."
        )
    return values, warnings


def _join(first: _Table, second: _Table) -> _Table:
    for name in ("rows", "categories", "periods"):
        old, new = getattr(first, name), getattr(second, name)
        changed = [
            f"'{old[code]}' and '{new[code]}'" for code in new if code in old and old[code] != new[code]
        ]
        if changed:
            first.warnings.append(f"The same BPS code has different labels across years: {changed[0]}.")
        old.update({code: label for code, label in new.items() if code not in old})
    first.years.update(second.years)
    first.values += second.values
    first.replies += second.replies
    first.warnings += [warning for warning in second.warnings if warning not in first.warnings]
    first.notes += [note for note in second.notes if note not in first.notes]
    return first


def _source(client: BpsClient, ref: Ref, table: _Table, period: str) -> Source:
    region = resolve(client, ref.region)
    return source(
        table.replies,
        ref=str(ref),
        title=table.title,
        publisher=region.publisher,
        region=region.full_name,
        period=period,
        unit=table.unit,
        page_url=page_url(ref, region, table.title),
        last_updated=table.updated,
    )


def get(client: BpsClient, ref: Ref, selection: Selection) -> Dataset:
    listed = available(client, ref)
    years, warnings = choose_years(listed, selection)
    latest_only = selection.start_year is None and selection.end_year is None
    if latest_only:
        # The newest listed year can still be empty, so its predecessors come along in the same request.
        years = sorted(listed)[-MAX_YEARS_PER_REQUEST:]
    # One year alone does not show whether its unit differs from that of the other years.
    before = [year for year in sorted(listed) if year < years[0]][-1:] if len(years) == 1 else []
    codes = [code for year in [*before, *years] for code in listed[year]]
    table = _fetch(client, ref, codes, selection.language)
    levels = by_label(client, ref.region, table.rows)
    rows = choose(list(table.rows.items()), selection.rows, "row", warnings, levels)
    rows = at_level(rows, levels, selection.level)
    whole = totals(resolve(client, ref.region), table.rows, levels)
    if selection.level:
        warnings += unplaced(table.rows, levels, whole)
    categories = choose(list(table.categories.items()), selection.categories, "category", warnings)
    periods = choose(list(table.periods.items()), selection.periods, "period", warnings)
    values = sorted(
        (
            value
            for value in table.values
            if year_of(table.years[value.year]) in years
            and (rows is None or value.row in rows)
            and (categories is None or value.category in categories)
            and (periods is None or value.period in periods)
        ),
        key=lambda value: value.order,
    )

    if latest_only:
        filled = {year_of(table.years[value.year]) or 0 for value in values if value.value is not None}
        latest = max(filled, default=years[-1])
        if latest != years[-1]:
            warnings.append(
                f"BPS lists {years[-1]} without figures. {latest} is the latest year with figures."
            )
        years = [latest]
        values = [value for value in values if year_of(table.years[value.year]) == latest]

    # A year, period and category without a single value was not published; one line says that better
    # than a block of empty cells. Single gaps inside a published block stay visible as empty cells.
    published = {(v.category, v.year, v.period) for v in values if v.value is not None}
    blocks = dict.fromkeys((v.category, v.year, v.period) for v in values)
    show_category = any(label.casefold() not in _NO_CATEGORY for label in table.categories.values())
    show_period = len(table.periods) > 1
    empty = _empty_blocks(table, [block for block in blocks if block not in published], show_category)

    cells: list[list[Cell]] = []
    for value in values:
        if (value.category, value.year, value.period) not in published:
            continue
        year = table.years[value.year]
        cells.append(
            [
                value.row,
                table.rows[value.row],
                *([table.categories[value.category]] if show_category else []),
                int(year) if year.isdigit() else year,
                *([table.periods[value.period]] if show_period else []),
                value.value,
            ]
        )
    columns = [
        "code",
        table.row_name,
        *(["category"] if show_category else []),
        "year",
        *(["period"] if show_period else []),
        "value",
    ]
    return Dataset(
        title=table.title,
        columns=columns,
        rows=cells,
        definition=table.definition or None,
        decimals=table.decimals,
        empty=empty,
        notes=table.notes,
        warnings=warnings
        + table.warnings
        + _unit_warning(table)
        + _code_warning(table)
        + _too_large(ref, table, values)
        + _general_warnings(table, years[-1] if latest_only else max(listed)),
        source=_source(client, ref, table, ", ".join(years_text(years))),
        measures=("value",),
        levels=levels,
        totals=whole,
    )


def _general_warnings(table: _Table, latest: int) -> list[str]:
    texts = [table.title, *table.notes]
    return [
        *stale_warning(latest, table.replies[0].fetched_at),
        *gaps(unit=table.unit, definition=table.definition, notes=table.notes),
        *month_warning(table.periods.values(), texts),
        *signals([*texts, *table.periods.values()]),
    ]


def _unit_warning(table: _Table) -> list[str]:
    """BPS sometimes changes from thousands to units between two years and keeps the unit it states."""
    by_year: dict[int, dict[tuple[str, str, str], float]] = defaultdict(dict)
    for value in table.values:
        if value.value:
            by_year[year_of(table.years[value.year]) or 0][value.row, value.category, value.period] = (
                value.value
            )
    found = []
    years = sorted(by_year)
    for earlier, later in zip(years, years[1:]):
        old, new = by_year[earlier], by_year[later]
        ratios = [math.log10(abs(new[key] / old[key])) for key in new if key in old]
        if not ratios or abs(median(ratios)) < math.log10(_CHANGE_OF_UNIT):
            continue
        times = f"{10 ** abs(median(ratios)):,.0f}"
        size = f"{times} times those" if median(ratios) > 0 else f"1/{times} of those"
        found.append(
            f"The figures of {later} are about {size} of {earlier} in the same rows, so they are probably "
            f"not in the same unit, although BPS states {table.unit or 'none'} for both. Compare with "
            "another table or publication before using them, and mention it."
        )
    return found


def _too_large(ref: Ref, table: _Table, shown: list[_Value]) -> list[str]:
    """Figures above the total of their column, looked up in the whole table and named if they are shown."""
    totals = [code for code, name in table.rows.items() if code in (_INDONESIA, ref.region) or is_total(name)]
    if len(totals) != 1:
        return []
    columns: dict[tuple[str, str, str], dict[str, float]] = defaultdict(dict)
    for value in table.values:
        if value.value is not None:
            columns[value.category, value.year, value.period][value.row] = value.value
    found = []
    for category, year, period in dict.fromkeys((v.category, v.year, v.period) for v in shown):
        parts = columns.get((category, year, period), {})
        total = parts.pop(totals[0], None)
        names = (table.categories[category], table.years[year], table.periods[period])
        what = " ".join(name for name in names if name.casefold() not in _NO_CATEGORY)
        wrong = over_total(parts, total) if total is not None else None
        if total is not None and wrong and any(value.row == wrong for value in shown):
            found.append(total_warning(table.rows[wrong], what, parts[wrong], total))
    return found


def _code_warning(table: _Table) -> list[str]:
    regions = re.search(r"wilayah|provinsi|kabupaten|kota\b|province|regency", table.row_name, re.IGNORECASE)
    if not regions or any(len(code) >= 4 for code in table.rows):
        return []
    return ["code is the row number in this table, not the BPS region code. Join tables by region name."]


def _empty_blocks(table: _Table, blocks: list[tuple[str, str, str]], show_category: bool) -> list[str]:
    grouped: dict[tuple[str, str], list[str]] = defaultdict(list)
    for category, year, period in blocks:
        grouped[(year, period)].append(category)
    found = []
    for (year, period), categories in grouped.items():
        name = f"{table.years[year]} {table.periods[period]}".strip()
        if show_category and len(categories) < len(table.categories):
            name += f" ({', '.join(table.categories[category] for category in categories)})"
        found.append(name)
    return found


def describe(client: BpsClient, ref: Ref, language: str) -> DescribeResult:
    listed = available(client, ref)
    latest = max(listed)
    table = _fetch(client, ref, listed[latest][:1], language)
    spans = years_text(listed)
    region = resolve(client, ref.region)
    levels = by_label(client, ref.region, table.rows)
    related = []
    for entry in table.related:
        other = table_ref(str(entry.get("id")), ref.region)
        if other:
            related.append(f"{other} | {plain(entry.get('title'))}")
    dimensions = [
        dimension("rows: " + table.row_name, list(table.rows.values())),
        dimension("categories", list(table.categories.values())),
        dimension("periods", list(table.periods.values())),
    ]
    return description(
        title=table.title,
        kind="dynamic table",
        years=spans,
        dimensions=dimensions,
        definition=table.definition,
        notes=table.notes,
        warnings=mixed_warning(levels, totals(region, table.rows, levels)) + _general_warnings(table, latest),
        related=related,
        next_step="Get figures with start_year and end_year; filter with rows, categories and periods. "
        "A listed year can still be empty for some rows.",
        source=_source(client, ref, table, ", ".join(spans)),
    )

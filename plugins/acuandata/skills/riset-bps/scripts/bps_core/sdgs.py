"""Datasets of the separate SDGs service. It uses the same key, sent in a header."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .client import DAY, HOUR, BpsClient, Reply
from .dataset import (
    Dataset,
    Selection,
    choose,
    choose_years,
    description,
    dimension,
    signals,
    stale_warning,
    year_of,
    years_text,
)
from .errors import BpsError
from .models import Cell, DescribeResult, Source
from .provenance import source
from .ranking import at_level, by_code
from .refs import Ref
from .text import plain

PAGE = "https://webapi.bps.go.id/documentation/"
_NO_PAGE = (
    "This dataset has no public page of its own. Cite the WebAPI service and give the dataset name and id."
)
_NO_UNIT = (
    "BPS sends no unit and no definition with SDGs datasets. Take the unit from the title, and the "
    "definition from the SDGs metadata document of BPS. Do not fill them in from memory."
)


def goals(client: BpsClient) -> list[dict[str, Any]]:
    return list(client.get("/v1/sdgs/goals", ttl=DAY).data["data"]["sdgsGoals"])


def datasets(client: BpsClient, query: dict[str, object]) -> tuple[list[dict[str, Any]], int, int]:
    """Datasets on one page, the number of pages and the total. BPS accepts one filter at a time."""
    found = client.get("/v1/sdgs/datasets", query, ttl=DAY).data["data"]["sdgsDatasets"]
    return (
        list(found.get("content") or []),
        int(found.get("totalPages") or 0),
        int(found.get("totalElements") or 0),
    )


@dataclass(frozen=True)
class _Answer:
    title: str
    rows: list[dict[str, Any]]
    indicators: list[str]
    survey: str
    reply: Reply


def _fetch(client: BpsClient, ref: Ref) -> _Answer:
    # "catalogue" holds the same rows as "data" and also says which indicator and survey they belong to.
    reply = client.get(f"/v1/sdgs/datasets/{ref.id}/catalogue", ttl=HOUR)
    answer = reply.data.get("data")
    rows = answer.get("data") if isinstance(answer, dict) else None
    if not isinstance(rows, list) or not rows:
        raise BpsError("no_data", f"BPS returned no figures for {ref}.", "Choose another dataset.")
    metadata = answer.get("metadata") or {}
    indicators = []
    for entry in metadata.get("sdgsIndicators") or []:
        indicator, target = entry.get("sdgsIndicator") or {}, entry.get("sdgsTarget") or {}
        indicators.append(f"SDGs indicator {indicator.get('number')}: {plain(indicator.get('name'))}")
        indicators.append(f"Target {target.get('number')}: {plain(target.get('name'))}")
    survey = metadata.get("msKegiatan") or {}
    held = " ".join(str(part) for part in (survey.get("judulKegiatan"), survey.get("tahun")) if part)
    return _Answer(plain(rows[0]["sdgsDataset"]["name"]), rows, indicators, plain(held), reply)


def _region(row: dict[str, Any]) -> tuple[str, str]:
    region = row.get("region") or {}
    return str(region.get("regionCode") or ""), plain(region.get("regionName") or region.get("regionLevel"))


def _categories(rows: list[dict[str, Any]]) -> list[tuple[str, str]]:
    found = []
    for number in range(1, 6):
        key = f"itemCategory{number}"
        name = next(
            (plain(r[key]["itemCategoryName"]) for r in rows if (r.get(key) or {}).get("itemCategoryName")),
            "",
        )
        if name:
            found.append((key, name))
    return found


def _number(text: object) -> float | int | None:
    """This service writes decimals with a dot."""
    try:
        value = float(str(text))
    except ValueError:
        return None
    return int(value) if value.is_integer() and "." not in str(text) else value


def _source(ref: Ref, answer: _Answer, period: str) -> Source:
    return source(
        [answer.reply],
        ref=str(ref),
        title=answer.title,
        publisher="Badan Pusat Statistik",
        region="see the rows",
        period=period,
        survey=answer.survey,
        page_url=PAGE,
    )


def get(client: BpsClient, ref: Ref, selection: Selection) -> Dataset:
    answer = _fetch(client, ref)
    rows = answer.rows
    published = {year for row in rows if (year := year_of(row.get("period"))) is not None}
    years, warnings = choose_years(published, selection) if published else ([], [])
    categories = _categories(rows)
    places = list(dict.fromkeys(_region(row) for row in rows))
    levels = by_code(code for code, _ in places)
    regions = choose(places, selection.rows, "row", warnings, levels)
    regions = at_level(regions, levels, selection.level)
    labels = dict.fromkeys(plain(row[key]["categoryName"]) for key, _ in categories for row in rows)
    wanted = choose([(name, name) for name in labels if name], selection.categories, "category", warnings)
    with_error = any(row.get("rse") for row in rows)
    cells: list[list[Cell]] = []
    unread = 0
    for row in rows:
        code, area = _region(row)
        names = [plain(row[key]["categoryName"]) for key, _ in categories]
        year = year_of(row.get("period"))
        if (
            (year is not None and year not in years)
            or (regions is not None and code not in regions)
            or (wanted is not None and not wanted.intersection(names))
        ):
            continue
        value = _number(row.get("value"))
        unread += value is None
        cells.append(
            [
                code,
                area,
                *names,
                str(row.get("period") or ""),
                value,
                *([_number(row.get("rse"))] if with_error else []),
            ]
        )
    if unread:
        warnings.append(f"{unread} rows have no numeric value and are left empty.")
    return Dataset(
        title=answer.title,
        columns=[
            "code",
            "area",
            *(name for _, name in categories),
            "period",
            "value",
            *(["rse"] if with_error else []),
        ],
        rows=cells,
        notes=answer.indicators,
        warnings=[*warnings, *_warnings(answer, published)],
        source=_source(ref, answer, ", ".join(years_text(years))),
        measures=("value",),
        levels=levels,
    )


def _warnings(answer: _Answer, published: set[int]) -> list[str]:
    old = stale_warning(max(published, default=None), answer.reply.fetched_at)
    return [*old, _NO_UNIT, _NO_PAGE, *signals([answer.title])]


def describe(client: BpsClient, ref: Ref, language: str) -> DescribeResult:
    answer = _fetch(client, ref)
    rows = answer.rows
    published = {year for row in rows if (year := year_of(row.get("period"))) is not None}
    years = years_text(published)
    return description(
        title=answer.title,
        kind="SDGs dataset",
        years=years,
        dimensions=[
            dimension("area", list(dict.fromkeys(_region(row)[1] for row in rows))),
            *(
                dimension(name, list(dict.fromkeys(plain(row[key]["categoryName"]) for row in rows)))
                for key, name in _categories(rows)
            ),
        ],
        notes=answer.indicators,
        warnings=_warnings(answer, published),
        next_step="Get figures with start_year and end_year; without years only the latest year is returned.",
        source=_source(ref, answer, ", ".join(years)),
    )

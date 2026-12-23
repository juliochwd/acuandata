"""Static tables: an Excel sheet published as HTML. Cells are passed on exactly as BPS shows them."""

from __future__ import annotations

from typing import Any

from .client import HOUR, BpsClient, Reply
from .dataset import Dataset, Selection, description, signals, stale_warning, year_of
from .errors import BpsError
from .models import Cell, DescribeResult, Source
from .provenance import source
from .refs import Ref, page_url
from .regions import resolve
from .text import plain, table_grid

_AS_SHOWN = (
    "Cells are text exactly as BPS shows them. Work out from the table itself whether a dot or a comma marks "
    "decimals before converting them to numbers. BPS sends no unit, period or definition apart from the "
    "table: read them in its title, header rows and footnotes, and do not guess them."
)


def _fetch(client: BpsClient, ref: Ref, language: str) -> tuple[dict[str, Any], list[list[str]], Reply]:
    lang = "eng" if language == "en" else "ind"
    reply = client.get(
        f"/v1/api/view/domain/{ref.region}/model/statictable/lang/{lang}/id/{ref.id}", ttl=HOUR
    )
    record = reply.data.get("data")
    grid = table_grid(str(record.get("table") or "")) if isinstance(record, dict) else []
    if not isinstance(record, dict) or not grid:
        raise BpsError("not_found", f"BPS has no static table {ref}.", "Search again and use a returned ref.")
    return record, grid, reply


def _source(client: BpsClient, ref: Ref, record: dict[str, Any], reply: Reply) -> Source:
    region = resolve(client, ref.region)
    title = plain(record.get("title"))
    return source(
        [reply],
        ref=str(ref),
        title=title,
        publisher=region.publisher,
        region=region.full_name,
        period="see the table",
        page_url=page_url(ref, region, title),
        last_updated=str(record.get("updt_date") or record.get("cr_date") or "")[:10],
    )


def _age_warning(record: dict[str, Any], reply: Reply) -> list[str]:
    changed = year_of(record.get("updt_date") or record.get("cr_date"))
    return stale_warning(changed, reply.fetched_at, "BPS last changed this table in")


def _unmerged(row: list[str]) -> list[Cell]:
    """A title or footnote merged over the full width is shown once."""
    if len(row) > 1 and len(set(row)) == 1:
        return [row[0], *[None] * (len(row) - 1)]
    return list(row)


def get(client: BpsClient, ref: Ref, selection: Selection) -> Dataset:
    record, grid, reply = _fetch(client, ref, selection.language)
    warnings = [_AS_SHOWN]
    if (
        selection.start_year
        or selection.end_year
        or selection.categories
        or selection.periods
        or selection.rows
    ):
        warnings.append("Filters do not apply to static tables. The whole table is returned.")
    title = plain(record.get("title"))
    texts = [title, *(cell for row in grid for cell in row if len(cell) > 40)]
    return Dataset(
        title=title,
        columns=[f"column {number}" for number in range(1, len(grid[0]) + 1)],
        rows=[_unmerged(row) for row in grid],
        warnings=warnings + _age_warning(record, reply) + signals(texts),
        source=_source(client, ref, record, reply),
    )


def describe(client: BpsClient, ref: Ref, language: str) -> DescribeResult:
    record, grid, reply = _fetch(client, ref, language)
    title = plain(record.get("title"))
    long_cells = [cell for row in grid for cell in row if len(cell) > 40 and cell != title]
    return description(
        title=title,
        kind="static table",
        years=[],
        notes=[
            f"{len(grid)} rows and {len(grid[0])} columns, header rows and footnotes included.",
            *dict.fromkeys(long_cells),
        ][:20],
        warnings=[_AS_SHOWN, *_age_warning(record, reply), *signals([title, *long_cells])],
        next_step="Get the whole table; year and label filters do not apply to static tables.",
        source=_source(client, ref, record, reply),
    )

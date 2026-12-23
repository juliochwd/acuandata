"""The operations offered to people and agents. The MCP tools and the command line are thin layers on this."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Callable

from . import catalog, census, concepts, documents, dynamic, export, sdgs, settings, static, trade, yearbook
from .client import BpsClient
from .dataset import Dataset, Selection
from .errors import BpsError
from .models import DataResult, DescribeResult, DocumentResult, ListResult, SaveResult
from .ranking import ranked, with_levels
from .refs import Ref, parse
from .regions import shared_name

_GET: dict[str, Callable[[BpsClient, Ref, Selection], Dataset]] = {
    "var": dynamic.get,
    "static": static.get,
    "simdasi": yearbook.get,
    "census": census.get,
    "sdgs": sdgs.get,
    "trade": trade.get,
}
_DESCRIBE: dict[str, Callable[[BpsClient, Ref, str], DescribeResult]] = {
    "var": dynamic.describe,
    "static": static.describe,
    "simdasi": yearbook.describe,
    "census": census.describe,
    "sdgs": sdgs.describe,
}


class Service:
    def __init__(self, client: BpsClient | None = None) -> None:
        self.client = client or BpsClient(cache_dir=settings.cache_dir())

    def search(
        self,
        query: str,
        kind: str = "table",
        region: str = "Indonesia",
        page: int = 1,
        released_from: str | None = None,
        released_to: str | None = None,
    ) -> ListResult:
        found = catalog.search(
            self.client,
            query,
            kind=kind,
            region=region,
            page=page,
            released_from=released_from,
            released_to=released_to,
        )
        found["warnings"] = shared_name(self.client, region) + found["warnings"]
        return found

    def browse(
        self,
        topic: str,
        region: str = "Indonesia",
        within: str | None = None,
        year: int | None = None,
        page: int = 1,
    ) -> ListResult:
        found = catalog.browse(self.client, topic, region=region, within=within, year=year, page=page)
        found["warnings"] = shared_name(self.client, region) + found["warnings"]
        return found

    def lookup(self, kind: str, text: str) -> ListResult:
        return catalog.lookup(self.client, kind, text)

    def describe(self, ref: str, language: str = "id") -> DescribeResult:
        parsed = parse(ref, self.client)
        if parsed.kind not in _DESCRIBE:
            raise BpsError(
                "invalid_ref", f"{ref} is not a table.", "Open documents with the document operation."
            )
        result = _DESCRIBE[parsed.kind](self.client, parsed, language)
        result["concepts"] = concepts.for_table(result["source"]["ref"])
        if not result["concepts"]:
            unexplained = concepts.unexplained(result["source"]["ref"])
            result["next_step"] += f" {concepts.UNEXPLAINED if unexplained else concepts.NO_NOTE}"
        return result

    def dataset(self, ref: str, selection: Selection) -> Dataset:
        parsed = parse(ref, self.client)
        if parsed.kind not in _GET:
            raise BpsError(
                "invalid_ref", f"{ref} is not a table.", "Open documents with the document operation."
            )
        found = _GET[parsed.kind](self.client, parsed, selection)
        return ranked(found, selection.sort) if selection.sort else with_levels(found)

    def data(self, ref: str, selection: Selection, offset: int = 0, limit: int = 200) -> DataResult:
        return window(self.dataset(ref, selection), offset, limit, in_order=selection.sort is not None)

    def trade(
        self,
        flow: str,
        hs_codes: Sequence[str],
        selection: Selection,
        frequency: str = "annual",
        group_by: Sequence[str] = (),
        offset: int = 0,
        limit: int = 200,
    ) -> DataResult:
        ref = trade.make_ref(flow, frequency, hs_codes, group_by)
        return window(trade.get(self.client, ref, selection), offset, limit, in_order=True)

    def document(self, ref: str, with_download: bool = False) -> DocumentResult:
        if ref.startswith("concept:"):
            return concepts.get(ref)
        parsed = parse(ref, self.client)
        if parsed.kind not in ("pub", "brs", "news"):
            raise BpsError("invalid_ref", f"{ref} is not a document.", "Describe tables instead.")
        return documents.get(self.client, parsed, with_download=with_download)

    def save(self, ref: str, selection: Selection, name: str, folder: str | None = None) -> SaveResult:
        export.output_folder(folder)  # Refuse a wrong folder before asking BPS for anything.
        return export.save(self.dataset(ref, selection), selection, name, folder)


def _shortened(definition: str | None, limit: int = 3000) -> str | None:
    if not definition or len(definition) <= limit:
        return definition or None
    return definition[:limit] + "... (cut off here; describe the table for the rest)"


def window(dataset: Dataset, offset: int, limit: int, *, in_order: bool = False) -> DataResult:
    """The requested part of a dataset, honest about what is left out."""
    total = len(dataset.rows)
    end = offset + limit
    step = None
    if end < total:
        step = (
            f"Rows {offset + 1}-{end} of {total}. Narrow the filters, continue with offset {end}, "
            "or save the dataset to a file to get everything."
        )
        if dataset.measures and not in_order:
            step += " These rows are in the order of the table. To find the highest or lowest, set sort."
    return {
        "title": dataset.title,
        "columns": dataset.columns,
        "rows": dataset.rows[offset:end],
        "total_rows": total,
        "offset": offset,
        "truncated": end < total or offset > 0,
        "next_step": step,
        "definition": _shortened(dataset.definition),
        "concepts": concepts.for_table(dataset.source["ref"]),
        "decimals": dataset.decimals,
        "empty": dataset.empty,
        "flags": dataset.flags[:100],
        "notes": dataset.notes,
        "warnings": dataset.warnings
        + ([concepts.UNEXPLAINED] if concepts.unexplained(dataset.source["ref"]) else [])
        + (
            [f"{len(dataset.flags) - 100} more flags are in the saved file."]
            if len(dataset.flags) > 100
            else []
        ),
        "source": dataset.source,
    }

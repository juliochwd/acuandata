"""Shapes of the results. They double as the output schemas of the MCP tools."""

from __future__ import annotations

import sys
from typing import List, Optional, Union

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:
    try:  # Schema generators need this variant before Python 3.12; plain scripts do not have it.
        from typing_extensions import TypedDict
    except ImportError:
        from typing import TypedDict

# `List`/`Optional`/`Union` stay in their typing spelling because these annotations are evaluated at
# runtime by schema generators and this module must import on Python 3.9.
Cell = Union[str, int, float, None]


class Source(TypedDict):
    """Where the figures come from. Keep it next to any number that is reused."""

    ref: str
    title: str
    publisher: str
    region: str
    period: str
    unit: Optional[str]
    survey: Optional[str]
    page_url: str
    api_urls: List[str]
    last_updated: Optional[str]
    accessed_at: str
    from_cache: bool
    citation: str
    attribution: str


class Flag(TypedDict):
    """A mark BPS put on one value, for example `*` for a preliminary figure."""

    row: str
    column: str
    mark: str
    meaning: str


class Concept(TypedDict):
    """A note on what an indicator means, kept with this software. Not a text of BPS."""

    ref: str
    name: str
    match: str
    meaning: str
    pitfalls: str


class DataResult(TypedDict):
    title: str
    columns: List[str]
    rows: List[List[Cell]]
    total_rows: int
    offset: int
    truncated: bool
    next_step: Optional[str]
    definition: Optional[str]
    concepts: List[Concept]
    decimals: Optional[int]
    empty: List[str]
    flags: List[Flag]
    notes: List[str]
    warnings: List[str]
    source: Source


class Dimension(TypedDict):
    name: str
    values: List[str]
    total: int


class Column(TypedDict):
    name: str
    unit: Optional[str]
    definition: Optional[str]


class DescribeResult(TypedDict):
    title: str
    kind: str
    years: List[str]
    dimensions: List[Dimension]
    columns: List[Column]
    definition: Optional[str]
    concepts: List[Concept]
    notes: List[str]
    warnings: List[str]
    related: List[str]
    next_step: str
    source: Source


class Item(TypedDict):
    ref: Optional[str]
    title: str
    detail: str
    url: Optional[str]


class ListResult(TypedDict):
    items: List[Item]
    page: int
    pages: int
    total: int
    truncated: bool
    next_step: Optional[str]
    warnings: List[str]


class DocumentResult(TypedDict):
    title: str
    kind: str
    summary: str
    released: Optional[str]
    catalog_number: Optional[str]
    publication_number: Optional[str]
    issn: Optional[str]
    file_size: Optional[str]
    download_url: Optional[str]
    related: List[str]
    warnings: List[str]
    ris: Optional[str]
    source: Source


class SaveResult(TypedDict):
    data_file: str
    excel_file: str
    citation_file: str
    source_file: str
    rows: int
    sha256: str
    columns: List[str]
    warnings: List[str]
    source: Source

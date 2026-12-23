"""References shared by all tools, and the public BPS pages they stand for.

var:3500:497                dynamic table (variable 497 of the Jawa Timur office)
static:0000:1494            static table
simdasi:3500:<table id>     yearbook table ("Daerah Dalam Angka")
census:sp2020:1             census dataset
sdgs:2                      dataset of the SDGs service
trade:export:annual:09      foreign trade by HS code
pub:, brs:, news:           publication, press release, news item
"""

from __future__ import annotations

import base64
import binascii
import re
from dataclasses import dataclass
from urllib.parse import unquote

from .client import BpsClient
from .errors import BpsError
from .regions import Region, all_regions
from .text import slug

TABLE_KINDS = {"1": "static", "2": "var", "3": "simdasi"}
_SOURCES = {kind: number for number, kind in TABLE_KINDS.items()}
_REGIONAL = {"var", "static", "simdasi", "pub", "brs", "news"}
_PATTERNS = {
    "var": r"\d+",
    "static": r"\d+",
    "simdasi": r"[A-Za-z0-9+/=]+",
    "pub": r"[0-9a-f]+",
    "brs": r"\d+",
    "news": r"\d+",
    "census": r"\d+",
}
_PAGE_URL = re.compile(r"(https?://[\w.-]*bps\.go\.id)/(?:id|en)/statistics-table/[123]/([^/?#]+)")


@dataclass(frozen=True)
class Ref:
    kind: str
    region: str
    id: str

    def __str__(self) -> str:
        return ":".join(part for part in (self.kind, self.region, self.id) if part)


def table_ref(official_id: str, region: str) -> Ref | None:
    """Turn the table id BPS uses in search results and web addresses into a ref."""
    try:
        decoded = base64.b64decode(official_id, validate=True).decode("ascii")
    except (binascii.Error, UnicodeDecodeError):
        return None
    table, _, rest = decoded.partition("#")
    source, _, owner = rest.partition("#")
    kind = TABLE_KINDS.get(source)
    if kind is None or not table:
        return None
    # Yearbook ids also name the office that owns the table.
    return Ref(kind, owner or region, table)


def official_id(ref: Ref) -> str:
    if ref.kind == "simdasi":
        return base64.b64encode(f"{ref.id}#3#{ref.region}".encode()).decode()
    return base64.b64encode(f"{ref.id}#{_SOURCES[ref.kind]}".encode()).decode()


def page_url(
    ref: Ref, region: Region, title: str, *, released: str | None = None, year: int | None = None
) -> str:
    """The public page of a table or document. BPS finds it by id, the title part is decoration."""
    if ref.kind in _SOURCES:
        page = f"{region.website}/id/statistics-table/{_SOURCES[ref.kind]}/{official_id(ref)}/{slug(title)}"
        # Yearbook pages answer with an error unless the address names a year.
        return f"{page}.html?year={year}" if ref.kind == "simdasi" else f"{page}.html"
    section = {"pub": "publication", "brs": "pressrelease", "news": "news"}[ref.kind]
    date = (released or "")[:10].replace("-", "/")
    return f"{region.website}/id/{section}/{date}/{ref.id}/{slug(title)}.html" if date else region.website


def parse(text: str, client: BpsClient) -> Ref:
    """Read a ref, or the address of a table page on a bps.go.id website."""
    value = text.strip()
    link = _PAGE_URL.match(value)
    if link:
        offices = {region.website.split("://")[-1]: region.code for region in all_regions(client)}
        office = offices.get(link.group(1).split("://")[-1])
        found = table_ref(unquote(link.group(2)), office) if office else None
        if found:
            return found
    kind, _, rest = value.partition(":")
    if kind in _REGIONAL:
        region, _, identifier = rest.partition(":")
        if re.fullmatch(r"\d{4}", region) and re.fullmatch(_PATTERNS[kind], identifier):
            return Ref(kind, region, identifier)
    elif kind == "census":
        event, _, identifier = rest.partition(":")
        if re.fullmatch(r"[a-z]{2}\d{4}", event) and re.fullmatch(_PATTERNS[kind], identifier):
            return Ref(kind, event, identifier)
    elif (kind == "sdgs" and rest.isdigit()) or (kind == "trade" and rest):
        return Ref(kind, "", rest)
    raise BpsError(
        "invalid_ref",
        f"'{text[:120]}' is not a valid ref.",
        "Use a ref exactly as returned by a search or browse result, for example var:3500:497.",
    )

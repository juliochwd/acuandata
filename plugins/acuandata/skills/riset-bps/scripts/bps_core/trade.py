"""Exports and imports by HS code. BPS returns one row per port and partner country."""

from __future__ import annotations

import math
import re
from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime
from typing import Any
from urllib.parse import quote, unquote

from .client import DAY, HOUR, BpsClient, Reply
from .dataset import Dataset, Selection, choose, choose_years, full_label, similar, years_text
from .errors import BpsError
from .models import Cell
from .provenance import WIB, source
from .refs import Ref
from .text import plain

GROUPS = ("hs", "month", "country", "port")
PAGE = "https://www.bps.go.id/id/exim"
_HS_CODES = "/v1/api/list/model/hs-code"
_FLOWS = {"export": ("1", "Ekspor"), "import": ("2", "Impor")}
_FREQUENCIES = {"monthly": "1", "annual": "2"}
_MAX_CODES = 20
_FULL_LENGTH = 8
# The filters by their name in a ref, with the BPS field they read.
_FILTERS = {"country": "ctr", "port": "pod"}
_MAX_CODE_PAGES = 20
_COUNTRY_NAMES = {
    **dict.fromkeys(("cina", "china", "rrt", "rrc"), "Tiongkok"),
    **dict.fromkeys(("republik demokratik kongo", "kongo kinshasa", "zaire"), "Rep. Congo"),
    "rusia": "Fed Russia",
}
_TWO_CONGOS = (
    "BPS lists two countries of this name: 'Kongo' (code CG, with the capital Brazzaville) and 'Rep. Congo' "
    "(code CD, the Democratic Republic with the capital Kinshasa, earlier Zaire). Ask which one is meant."
)
# Two years fit in one answer; more would only make a slow request slower.
_YEARS_PER_REQUEST = 2


def make_ref(flow: str, frequency: str, codes: Sequence[str], group_by: Sequence[str]) -> Ref:
    """Trade has no table id, so the ref spells out the question."""
    clean = [re.sub(r"\D", "", code) for code in codes]
    groups = [group for group in GROUPS if group in group_by]
    return _parse_id(f"{flow}:{frequency}:{','.join(dict.fromkeys(clean))}:{','.join(groups)}")[0]


def _parse_id(identifier: str) -> tuple[Ref, str, str, list[str], list[str], dict[str, list[str]]]:
    flow, frequency, code_text, group_text, *filter_texts = [*identifier.split(":"), "", "", ""]
    codes = [code for code in code_text.split(",") if code]
    groups = [group for group in group_text.split(",") if group]
    lengths = {len(code) for code in codes}
    filters: dict[str, list[str]] = {}
    for text in filter(None, filter_texts):
        name, _, values = text.partition("=")
        filters[name] = [unquote(value) for value in values.split(",") if value]
    if (
        flow not in _FLOWS
        or frequency not in _FREQUENCIES
        or not set(groups) <= set(GROUPS)
        or not set(filters) <= set(_FILTERS)
    ):
        raise BpsError(
            "invalid_ref", "This trade ref is not valid.", "Use bps_get_trade to build the request."
        )
    if not codes or len(codes) > _MAX_CODES or not (lengths == {2} or min(lengths) >= 4):
        raise BpsError(
            "invalid_request",
            f"HS codes must be 1 to {_MAX_CODES} two-digit chapters or 1 to {_MAX_CODES} longer codes.",
            "Longer codes have 4 to 8 digits. Chapters cannot be mixed with longer codes in one request.",
        )
    if "month" in groups and frequency != "monthly":
        raise BpsError("invalid_request", "Months need monthly data.", "Set frequency to monthly.")
    ref = Ref("trade", "", f"{flow}:{frequency}:{','.join(codes)}:{','.join(groups)}")
    return ref, flow, frequency, codes, groups, filters


def official_name(text: str) -> str:
    """The name BPS gives a country that people often call otherwise."""
    return _COUNTRY_NAMES.get(text.strip().casefold(), text)


def unclear_country(name: str) -> list[str]:
    """A warning about a name that stands for two countries, although BPS writes it for only one."""
    return [_TWO_CONGOS] if re.fullmatch(r"[ck]ongo", name.strip(), re.IGNORECASE) else []


def _chosen(
    client: BpsClient, rows: list[Any], name: str, wanted: Sequence[str], what: str
) -> tuple[list[Any], list[str], list[str]]:
    """The rows of the countries or ports asked for, their full names, and warnings about unclear names."""
    if not wanted:
        return rows, [], []
    labels = [(value, value) for value in dict.fromkeys(plain(row[_FILTERS[name]]) for row in rows)]
    names: list[str] = []
    warnings: list[str] = []
    for text in wanted:
        asked = official_name(text) if name == "country" else text
        if not full_label(labels, asked):
            _refuse_absent(client, labels, name, asked, what)
        if name == "country":
            warnings += unclear_country(asked)
        matches = choose(labels, [asked], name, warnings) or set()
        names += [value for value, _ in labels if value in matches]
    names = list(dict.fromkeys(names))
    return [row for row in rows if plain(row[_FILTERS[name]]) in names], names, warnings


def _refuse_absent(
    client: BpsClient, labels: Sequence[tuple[str, str]], name: str, asked: str, what: str
) -> None:
    """A country or port that BPS knows but that has no records here must not turn into a similar one."""
    listed = client.pages(f"/v1/api/list/model/{name}", {"limit": 100}, ttl=7 * DAY).items
    known = [(str(row["id"]), plain(row[name])) for row in listed]
    codes = full_label(known, asked)
    if not codes:
        return
    official = "; ".join(label for code, label in known if code in codes)
    others = similar(asked, [label for _, label in labels])
    raise BpsError(
        "no_data",
        f"BPS has no records of {what} with the {name} {official}.",
        "Report that BPS lists none. That does not prove that there was no trade."
        + (
            f" Names in the records that look alike are something else: {'; '.join(others[:5])}."
            if others
            else ""
        ),
    )


def _scope(flow: str, kept: dict[str, list[str]]) -> str:
    """The filters as part of the title, because a filtered figure must not look like that of Indonesia."""
    before = {"country": "ke negara" if flow == "export" else "dari negara", "port": "melalui pelabuhan"}
    text = ""
    for name, names in kept.items():
        listed = ", ".join(names)
        text += f", {before[name]} {listed if len(listed) <= 200 else f'terpilih ({len(names)})'}"
    return text


def _quoted(names: Sequence[str]) -> str:
    return ",".join(quote(name, safe=" ") for name in names)


def _sum(parts: list[float | None]) -> Cell:
    known = [part for part in parts if part is not None]
    return round(math.fsum(known), 3) if known else None


def _amount(value: object) -> float | None:
    try:
        return float(str(value))
    except ValueError:
        return None


def _years(client: BpsClient) -> list[int]:
    return [int(row["year"]) for row in client.pages("/v1/api/list/model/year-exim-data", ttl=DAY).items]


def goods(client: BpsClient, text: str) -> tuple[list[Any], str]:
    """Chapters and full codes that match words or leading digits, in the newest edition BPS lists."""
    rows = client.pages(_HS_CODES, {"type": "1", "keyword": text, "limit": 100}, ttl=7 * DAY).items
    if not (text.isdigit() and len(text) == 2):
        rows += _last_codes(client, text)
    newest = max((str(row["hs"]) for row in rows), default="")
    rows = [row for row in rows if row["hs"] == newest]
    if text.isdigit():
        rows = [row for row in rows if str(row["id"]).startswith(text)]
    return rows, newest.upper()


def _last_codes(client: BpsClient, text: str) -> list[Any]:
    """Full codes from the end of the list, because BPS lists the oldest edition first."""
    query = {"type": "2", "keyword": text, "limit": 100}
    first = client.page(_HS_CODES, query, ttl=7 * DAY)
    rows: list[Any] = []
    for number in range(first.pages, max(0, first.pages - _MAX_CODE_PAGES), -1):
        page = first if number == 1 else client.page(_HS_CODES, {**query, "page": number}, ttl=7 * DAY)
        rows += page.items
        if len({row["hs"] for row in rows}) > 1:
            break
    return sorted(rows, key=lambda row: str(row["id"]))


def _expand(client: BpsClient, codes: list[str]) -> tuple[list[str], list[str]]:
    """BPS answers only for full codes, so headings are replaced by the full codes below them."""
    full: list[str] = []
    warnings = []
    for code in codes:
        if len(code) in (2, _FULL_LENGTH):
            full.append(code)
            continue
        rows, edition = goods(client, code)
        below = [str(row["id"]) for row in rows if len(str(row["id"])) == _FULL_LENGTH]
        if not below:
            raise BpsError("not_found", f"BPS lists no HS codes below {code}.", "Look the code up by name.")
        full += below
        warnings.append(f"HS {code} is the sum of the codes below it in {edition}: {', '.join(below)}.")
    return list(dict.fromkeys(full)), warnings


def _fetch(
    client: BpsClient, flow: str, frequency: str, codes: list[str], years: list[int]
) -> tuple[list[Any], list[Reply]]:
    level = "1" if len(codes[0]) == 2 else "2"
    rows: list[Any] = []
    replies: list[Reply] = []
    for first in range(0, len(codes), _MAX_CODES):
        some = ",".join(codes[first : first + _MAX_CODES])
        for start in range(0, len(years), _YEARS_PER_REQUEST):
            chunk = ",".join(str(year) for year in years[start : start + _YEARS_PER_REQUEST])
            reply = client.get(
                f"/v1/api/dataexim/sumber/{_FLOWS[flow][0]}/periode/{_FREQUENCIES[frequency]}"
                f"/kodehs/{some}/jenishs/{level}/tahun/{chunk}",
                ttl=HOUR,
            )
            rows += reply.data.get("data") or []
            replies.append(reply)
    return rows, replies


def get(client: BpsClient, ref: Ref, selection: Selection) -> Dataset:
    """Totals per year and per requested group. The sums are ours, so the result says so."""
    ref, flow, frequency, asked, groups, filters = _parse_id(ref.id)
    years, warnings = choose_years(_years(client), selection)
    codes, expanded = _expand(client, asked)
    warnings += expanded
    rows, replies = _fetch(client, flow, frequency, codes, years)
    if not rows:
        raise BpsError(
            "no_data",
            f"BPS has no {flow} records for HS {', '.join(asked)} in {years[0]}-{years[-1]}.",
            "Check the HS code with a lookup; codes change between HS editions. Report the gap.",
        )
    kept: dict[str, list[str]] = {}
    what = f"{flow} for HS {', '.join(asked)} in {', '.join(years_text(years))}"
    for name, wanted in (("country", selection.categories), ("port", selection.rows)):
        for asked_names in (filters.get(name, ()), wanted):
            rows, names, unclear = _chosen(client, rows, name, asked_names, what)
            warnings += unclear
            if names:
                kept[name] = names
    if kept:
        ref = Ref(ref.kind, "", ref.id + "".join(f":{n}={_quoted(v)}" for n, v in kept.items()))
        scope = " | ".join(f"{name}: {'; '.join(names)}" for name, names in kept.items())
        warnings.insert(0, f"These figures cover only {scope}. They are not the total of Indonesia.")

    fields = {"hs": "kodehs", "month": "bulan", "country": "ctr", "port": "pod"}
    totals: dict[tuple[Cell, ...], list[tuple[float | None, float | None]]] = defaultdict(list)
    for row in rows:
        key: tuple[Cell, ...] = (int(row["tahun"]), *(plain(row.get(fields[group])) for group in groups))
        totals[key].append((_amount(row.get("value")), _amount(row.get("netweight"))))
    cells: list[list[Cell]] = [
        [*key, _sum([v for v, _ in parts]), _sum([w for _, w in parts]), len(parts)]
        for key, parts in totals.items()
    ]
    for place, name in enumerate(("value", "weight")):
        lacking = sum(part[place] is None for parts in totals.values() for part in parts)
        if lacking:
            warnings.append(f"{lacking} of {len(rows)} BPS rows have no {name}. The sums leave them out.")
    # Largest value first within a year; monthly tables read in calendar order, as `[09] September` sorts.
    cells.sort(key=lambda row: -float(row[-3] or 0))
    month = 1 + groups.index("month") if "month" in groups else 0
    cells.sort(key=lambda row: (str(row[0]), str(row[month])))

    found = {plain(row["kodehs"])[1:].split("]")[0] for row in rows}
    absent = [code for code in codes if code not in found]
    editions = sorted({str(row.get("jenishs")) for row in rows if row.get("jenishs")})
    warnings.append(
        "value_usd and net_weight_kg are sums made by this tool over the BPS rows counted in bps_rows. "
        "Cite them as data from BPS, processed."
    )
    if len(editions) > 1:
        warnings.append(
            f"The figures mix HS editions {', '.join(editions)}. Codes may cover different goods."
        )
    if max(years) >= datetime.now(WIB).year:
        warnings.append(f"{max(years)} is not over, so its figures do not cover a full year.")
    goods_names = "; ".join(dict.fromkeys(plain(row["kodehs"]) for row in rows))
    if len(goods_names) >= 200:
        goods_names = ", ".join(asked)
    title = f"{_FLOWS[flow][1]} Indonesia menurut kode HS: {goods_names}{_scope(flow, kept)}"
    return Dataset(
        title=title,
        columns=["year", *groups, "value_usd", "net_weight_kg", "bps_rows"],
        rows=cells,
        decimals=3,
        empty=[f"HS {code}" for code in absent],
        notes=[
            plain(text)
            for name, text in (replies[0].data.get("metadata") or {}).items()
            if name in ("value", "netweight")
        ],
        warnings=warnings,
        source=source(
            replies,
            ref=str(ref),
            title=title,
            publisher="Badan Pusat Statistik",
            region="Indonesia",
            period=f"{years[0]}-{years[-1]}" if len(years) > 1 else str(years[0]),
            unit="US dollar (value), kilogram (net weight)",
            page_url=PAGE,
        ),
    )

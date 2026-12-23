"""What every kind of table is turned into, and the checks that apply to all of them."""

from __future__ import annotations

import difflib
import math
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field

from .errors import BpsError
from .models import Cell, Column, DescribeResult, Dimension, Flag, Source
from .provenance import moment
from .regions import stated_level
from .text import has_words, unspaced

_OLD_AFTER_YEARS = 3
ALL_ROWS = "(all rows)"
ALL_COLUMNS = "(all columns)"
_WEIGHTS = r"penimbang|dibobot|pembobot|\bweigh(?:ts?|ted|ting)\b|backcast"
# People who are "sementara tidak bekerja" are away from work for a while. Only figures are preliminary.
_PRELIMINARY = r"(?<!yang )(?<!namun )(?<!untuk )\bsementara\b(?! (?:tidak|belum|itu|waktu))"
_SAMPLING_ERROR = r"\bRSE\b|standard error|kualitas estimasi|kecukupan sampel"
_SIGNALS = (
    (
        r"tahun dasar|\d{4}\s*=\s*100|base year|\bseri \d{4}\b",
        "Base year: BPS mentions a base year. Do not compare or join values across different base years.",
    ),
    (
        r"pemekaran|bergabung|otonom|were included in|expansion",
        "Region change: regions were split or merged. Older figures cover the old boundaries.",
    ),
    (
        _WEIGHTS,
        "Weights: BPS weighted or recalculated the survey with another population projection in some years. "
        "Part of a change between those years can come from that. Name it next to the comparison.",
    ),
    (
        rf"^(?!.*(?:{_WEIGHTS}|{_SAMPLING_ERROR}))"
        rf".*(?:{_PRELIMINARY}|preliminary|provisional|estimasi|proyeksi)",
        "Status: BPS marks some figures as preliminary, estimated or projected.",
    ),
    (
        _SAMPLING_ERROR,
        "Sampling error: BPS leaves out or marks figures with a large relative standard error (RSE), because "
        "few respondents stand behind them. Such a gap is not zero. Say so.",
    ),
    (
        # A classification of hotels or areas is no change of method, one of industries or goods can be.
        r"metod(?:e|ologi)|method|\bKBLI\b|\bKBKI\b|\bSNA\b|perubahan klasifikasi|pengklasifikasian"
        r"|klasifikasi (?:baku|baru|lapangan|pengelompokan|tahun)|konsep baru|penyempurnaan|kerangka sampel",
        "Method: BPS mentions a method or classification. Check that it is the same for all years used.",
    ),
    (
        r"referensi waktu|time reference",
        "Reference time: the survey month differs between years.",
    ),
)
_MONTHS = (
    r"januari|februari|maret|april|\bmei\b|juni|juli|agustus|september|oktober|november|desember"
    r"|january|february|march|\bmay\b|june|july|august|october|december"
)
_SURVEYS_BY_MONTH = r"susenas|sakernas|survei sosial ekonomi nasional|survei angkatan kerja nasional"
_RULE_FOR_A_YEAR = r"tahun \d{4}.*\b(?:digunakan|menggunakan|dihitung|berdasarkan)\b"


@dataclass(frozen=True)
class Selection:
    """What the caller wants from a table. Empty fields mean no filter."""

    start_year: int | None = None
    end_year: int | None = None
    rows: tuple[str, ...] = ()
    categories: tuple[str, ...] = ()
    periods: tuple[str, ...] = ()
    area: str | None = None
    language: str = "id"
    level: str | None = None
    sort: str | None = None


@dataclass
class Dataset:
    title: str
    columns: list[str]
    rows: list[list[Cell]]
    source: Source
    definition: str | None = None
    decimals: int | None = None
    empty: list[str] = field(default_factory=list)
    flags: list[Flag] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    measures: tuple[str, ...] = ()
    """The columns with figures. The rows can be ranked by them."""
    levels: dict[str, str] = field(default_factory=dict)
    """The level of each region by its code. Empty for tables whose rows are no regions."""
    totals: frozenset[str] = frozenset()
    """Codes of the area that the whole table is about."""


def signals(texts: Iterable[str]) -> list[str]:
    """Warnings a researcher must see, each with the sentence from BPS that caused it."""
    sentences = [text for text in texts if text]
    found = []
    for pattern, warning in _SIGNALS:
        hits = [text for text in sentences if re.search(pattern, text, re.IGNORECASE | re.DOTALL)]
        if hits:
            quote = hits[-1] if len(hits[-1]) <= 220 else hits[-1][:217] + "..."
            more = f" ({len(hits)} notes mention this)" if len(hits) > 1 else ""
            found.append(f'{warning} BPS note: "{quote}"{more}')
    rules = [text for text in sentences if re.search(_RULE_FOR_A_YEAR, text, re.IGNORECASE)]
    if len(rules) > 1:
        found.append(
            "Rules differ by year: BPS notes describe different rules for different years. Read them before "
            f'comparing years. First note: "{rules[0][:200]}"'
        )
    return found


def gaps(*, unit: object, definition: object, notes: Sequence[str]) -> list[str]:
    """What BPS did not send with a table, so that nobody fills it in from memory."""
    explained = definition or any(re.search(r"definisi|konsep|definition|concept", n, re.I) for n in notes)
    parts = (("unit", unit), ("definition", explained), ("notes", notes))
    missing = [name for name, present in parts if not present]
    if not missing:
        return []
    return [
        f"BPS sends no {' and no '.join(missing)} with this table. Do not fill this in from memory. Look in "
        "the title, the related tables or the BPS publication on the subject, or say that BPS does not "
        "state it."
    ]


def month_warning(periods: Iterable[str], texts: Sequence[str]) -> list[str]:
    """Figures of a survey held in certain months, published under the bare year."""
    text = " ".join(texts)
    if any(label.casefold() not in {"tahun", "tahunan", "annual", "year", "yearly"} for label in periods):
        return []
    if not re.search(_SURVEYS_BY_MONTH, text, re.IGNORECASE) or re.search(_MONTHS, text, re.IGNORECASE):
        return []
    return [
        "BPS labels these figures with the year only, but the survey behind them is held in certain months. "
        "Look up the month in a BPS publication or press release before stating it."
    ]


def stale_warning(
    latest: int | None, asked_at: float, what: str = "The newest figures here are for"
) -> list[str]:
    if latest is None or moment(asked_at).year - latest < _OLD_AFTER_YEARS:
        return []
    return [
        f"{what} {latest}. Before calling them the latest, search for a newer table with other words, and on "
        "the website of the province or regency."
    ]


def is_total(name: str) -> bool:
    return re.match(r"(jumlah|total)\b", name, re.IGNORECASE) is not None


def over_total(parts: Mapping[str, float], total: float) -> str | None:
    """The one part that is larger than its total, where the other parts do add up below it.

    Averages, densities and rates are no sums. There the other parts exceed the total as well.
    """
    large = [name for name, part in parts.items() if part > total * 1.01]
    if total <= 0 or len(large) != 1 or len(parts) < 5 or min(parts.values()) < 0:
        return None
    rest = math.fsum(part for name, part in parts.items() if name != large[0])
    return large[0] if total / 2 <= rest <= total else None


def total_warning(name: str, what: str, part: float, total: float) -> str:
    return (
        f"Larger than its total: {name} has {part:,} in {what}, but the total is {total:,}. This is probably "
        "an error in the BPS table, such as another unit in one row. Do not use or correct the figure; "
        "compare with another year, another table or the publication, and report it."
    )


def namesakes(rows: Iterable[tuple[str, str]], levels: Mapping[str, str]) -> list[str]:
    """Several places behind one name, such as a district and the regency it lies in."""
    places: dict[str, set[str]] = {}
    for code, name in rows:
        if code:
            places.setdefault(name, set()).add(code)
    return [
        f"'{name}' stands for {len(codes)} places in this table: "
        f"{', '.join(' '.join(filter(None, (levels.get(code), code))) for code in sorted(codes))}. "
        "Tell them apart by code."
        for name, codes in places.items()
        if len(codes) > 1
    ]


def year_of(label: object) -> int | None:
    match = re.search(r"\d{4}", str(label))
    return int(match.group()) if match else None


def years_text(years: Iterable[int]) -> list[str]:
    """Compress 2019, 2020, 2021, 2023 to `2019-2021`, `2023`."""
    spans: list[list[int]] = []
    for year in sorted(set(years)):
        if spans and year == spans[-1][1] + 1:
            spans[-1][1] = year
        else:
            spans.append([year, year])
    return [str(first) if first == last else f"{first}-{last}" for first, last in spans]


def choose_years(available: Iterable[int], selection: Selection) -> tuple[list[int], list[str]]:
    """Years to fetch and warnings about requested years that do not exist. Default: the latest year."""
    published = sorted(set(available))
    if not published:
        raise BpsError("no_data", "BPS lists no periods for this table.", "Choose another table.")
    start, end = selection.start_year, selection.end_year
    if start is None and end is None:
        return [published[-1]], []
    if start is None:
        start = end
    if end is None and start is not None and start > published[-1]:
        raise BpsError(
            "no_data",
            f"BPS has no data in this table from {start} on.",
            f"Years available: {', '.join(years_text(published))}. Report the gap; do not estimate.",
        )
    if end is None:
        end = published[-1]
    if start is None or start > end:
        raise BpsError(
            "invalid_request",
            f"start_year {start} is after end_year {end}.",
            f"Years available: {', '.join(years_text(published))}.",
        )
    chosen = [year for year in published if start <= year <= end]
    if not chosen:
        raise BpsError(
            "no_data",
            f"BPS has no data in this table for {start}-{end}.",
            f"Years available: {', '.join(years_text(published))}. Report the gap; do not estimate.",
        )
    missing = [year for year in range(start, end + 1) if year not in chosen]
    if not missing:
        return chosen, []
    return chosen, [f"Not published in this table: {', '.join(years_text(missing))}."]


def choose(
    labels: Sequence[tuple[str, str]],
    wanted: Sequence[str],
    what: str,
    warnings: list[str],
    levels: Mapping[str, str] | None = None,
) -> set[str] | None:
    """Codes of the labels the caller asked for, or None for all of them.

    A code or a full label comes first, then labels that hold the text as whole words. A part of a word is no
    match, because Niger is not Nigeria. Something that matches nothing is an error, because silently
    dropping it would look like missing data. Every reading the caller might not expect is added to
    `warnings`. With the `levels` of the regions, Kota Malang is found where BPS writes only Malang.
    """
    if not wanted:
        return None
    codes: set[str] = set()
    for text in wanted:
        exact = full_label(labels, text, levels)
        found = exact or {code for code, label in labels if _holds(label, text)}
        if not found:
            names = list(dict.fromkeys(label for _, label in labels))
            raise BpsError(
                "unknown_label",
                f"This table has no {what} '{text}'.",
                f"Some of its {len(names)} labels: {'; '.join(similar(text, names) or names[:15])}. "
                "Use the labels as BPS writes them.",
            )
        warnings += _reading(labels, text, what, exact=exact, found=found)
        codes |= found
    return codes


def full_label(
    labels: Sequence[tuple[str, str]], text: str, levels: Mapping[str, str] | None = None
) -> set[str]:
    """Codes whose code or whole label is this text, apart from capitals, spaces and the word Kabupaten."""
    level, name = stated_level(text)
    if level and levels:
        of_level = {
            code for code, label in labels if levels.get(code) == level and stated_level(label)[1] == name
        }
        if of_level:
            return of_level
    needle = _normal(text)
    exact = {code for code, label in labels if needle in (_normal(code), _normal(label))}
    if exact:
        return exact
    kind, name = _bare(text)
    if kind:
        # BPS mostly writes regencies and provinces without the word that says what they are.
        exact = {code for code, label in labels if _bare(label) in ((kind, name), ("", name))}
    # BPS writes "D I YOGYAKARTA" in one table and "DI Yogyakarta" in the next.
    return exact or {code for code, label in labels if _letters(label) == _letters(text) != ""}


def similar(text: str, names: Sequence[str]) -> list[str]:
    """Names that share a word or the spelling with a text that fits none of them."""
    words = [word for word in _normal(text).split() if len(word) > 3]
    alike = [name for name in names if any(word in _normal(name) for word in words)][:10]
    return list(
        dict.fromkeys([*alike, *difflib.get_close_matches(text.split(" ", 1)[-1], names, n=5, cutoff=0.6)])
    )


def _reading(
    labels: Sequence[tuple[str, str]], text: str, what: str, *, exact: set[str], found: set[str]
) -> list[str]:
    shown = _listed(labels, found, codes=what == "row")
    if len(found) > 1:
        return [
            f"'{text}' fits {len(found)} {what} labels, and all of them are included: {shown}. "
            "Give the full label or the code to get only one."
        ]
    if not exact:
        return [f"No {what} is called '{text}'. It was read as {shown}. Check that this is what is meant."]
    if what not in {"row", "country", "port"} or _bare(text)[0] or not re.search(r"[^\W\d_]{3}", text):
        return []
    others = {code for code, label in labels if code not in found and _holds(label, text)}
    if not others:
        return []
    city = any(_normal(label) == f"kota {_normal(text)}" for _, label in labels)
    return [
        f"'{text}' was read as {shown}. Not included, although the name is in them: "
        f"{_listed(labels, others, codes=what == 'row')}."
        + (f" If the city is meant, ask for 'Kota {text.strip()}'." if city else "")
    ]


def _listed(labels: Sequence[tuple[str, str]], chosen: set[str], *, codes: bool) -> str:
    names = [
        f"{label} ({code})" if codes and code != label else label for code, label in labels if code in chosen
    ]
    return "; ".join(names[:12]) + (f" and {len(names) - 12} more" if len(names) > 12 else "")


def _normal(text: str) -> str:
    return unspaced(re.sub(r"\s+", " ", text)).strip().casefold()


def _bare(text: str) -> tuple[str, str]:
    """`Kabupaten Bandung` as regency and bandung. Cities keep their word, because BPS writes it as well."""
    match = re.match(r"(kab(?:upaten|\.)?|prov(?:insi|\.)?) (.+)", _normal(text))
    return (match[1][:3], match[2]) if match else ("", _normal(text))


def _holds(label: str, text: str) -> bool:
    return has_words(_normal(text), _normal(label))


def _letters(text: str) -> str:
    """The name without spaces and marks. Empty for labels such as 5-9, which would then look like 59."""
    name = re.sub(r"\bkep\.? ", "kepulauan ", text.casefold())
    return re.sub(r"[\W_]", "", name) if len(re.findall(r"[^\W\d_]", text)) > 3 else ""


def merge_flags(flags: list[Flag], rows: int, columns: int) -> list[Flag]:
    """Say once that a whole column or a whole row carries a mark instead of repeating it for every cell."""
    by_column: dict[tuple[str, str], list[Flag]] = {}
    for flag in flags:
        by_column.setdefault((flag["column"], flag["mark"]), []).append(flag)
    merged: list[Flag] = []
    by_row: dict[tuple[str, str], list[Flag]] = {}
    for group in by_column.values():
        if rows > 1 and len(group) == rows:
            merged.append({**group[0], "row": ALL_ROWS})
        else:
            for flag in group:
                by_row.setdefault((flag["row"], flag["mark"]), []).append(flag)
    for group in by_row.values():
        whole = columns > 1 and len(group) == columns
        merged += [{**group[0], "column": ALL_COLUMNS}] if whole else group
    return merged


def dimension(name: str, labels: Sequence[str], limit: int = 60) -> Dimension:
    return {"name": name, "values": list(labels[:limit]), "total": len(labels)}


def description(
    *,
    title: str,
    kind: str,
    years: list[str],
    source: Source,
    next_step: str,
    dimensions: list[Dimension] | None = None,
    columns: list[Column] | None = None,
    definition: str | None = None,
    notes: list[str] | None = None,
    warnings: list[str] | None = None,
    related: list[str] | None = None,
) -> DescribeResult:
    return {
        "title": title,
        "kind": kind,
        "years": years,
        "dimensions": dimensions or [],
        "columns": columns or [],
        "definition": definition or None,
        "concepts": [],
        "notes": notes or [],
        "warnings": warnings or [],
        "related": related or [],
        "next_step": next_step,
        "source": source,
    }

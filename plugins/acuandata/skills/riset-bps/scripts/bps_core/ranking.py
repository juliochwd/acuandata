"""Which level of government a row stands for, and ranking the rows of one level."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import replace

from .client import BpsClient
from .dataset import Dataset, is_total, namesakes
from .errors import BpsError
from .models import Cell
from .regions import ALIASES, NATIONAL, Region, all_regions, name_key, stated_level

LEVELS = {
    "province": ("province",),
    "regency_or_city": ("regency", "city"),
    "regency": ("regency",),
    "city": ("city",),
    "district": ("district",),
}
ORDERS = ("highest", "lowest")
_TIERS = {"national": 0, "province": 1, "regency": 2, "city": 2, "district": 3}
_TIER_NAMES = ("Indonesia", "provinces", "regencies or cities", "districts")
_INDONESIA = "9999"
_JAKARTA = "3100"
_NATION = ("indonesia", "nasional")
# Names that say by themselves that they hold all the others.
_TOTAL = re.compile(r"(grand |sub ?)?(jumlah|total)( keseluruhan)?|jumlah ?/ ?total|total ?/ ?jumlah")
_YEAR = re.compile(r"tahunan|setahun")
_AVERAGE = ("rata-rata", "rata rata", "rata - rata")
_PART_OF_YEAR = re.compile(r"(januari|triwulan|semester)\b")
# Names beside "Jumlah" that show that it is a number there and not the sum.
_RATE = re.compile(r"%|\b(persen|persentase|rasio|laju|rata-? ?rata)\b")
# Names that often stand for a group or for all rows, but can also be a row like the others.
_GROUP = re.compile(
    r"(\w{1,3}[.)] ?)?((sub ?)?(jumlah|total)|grand total|semua|seluruh|indeks umum|umum( nasional)?$"
    r"|rata-? ?rata$|nasional$|indonesia$"
    r"|pdb|pdrb|produk domestik (regional )?bruto|nilai tambah bruto atas)\b"
)


def level_of(code: str) -> str | None:
    """The level of a region code: 0 and 9999 are Indonesia, 35 or 3500 a province, 3302060 a district."""
    if not code.isdigit():
        return None
    if int(code) == 0 or code == _INDONESIA:
        return "national"
    if len(code) == 2 or re.fullmatch(r"\d\d(?:00|00000)", code):
        return "province"
    if len(code) == 4 or re.fullmatch(r"\d{4}000", code):
        return "city" if code[2] == "7" else "regency"
    return "district" if len(code) == 7 else None


def by_code(codes: Iterable[str]) -> dict[str, str]:
    return {code: level for code in codes if (level := level_of(code))}


def by_label(client: BpsClient, area: str, rows: Mapping[str, str]) -> dict[str, str]:
    """Levels of the rows of a dynamic table, whose codes are region codes or just row numbers.

    Codes count only if at least half of them have the name that BPS gives the region. Otherwise the names
    decide: provinces, and in the table of a province its own regencies and cities. If fewer than four in
    five rows are found, no row gets a level.
    """
    listed = {region.code: region for region in all_regions(client)}
    parts = [code for code, label in rows.items() if not is_total(label) and level_of(code) != "national"]
    named = [code for code in parts if code in listed and _same_name(rows[code], listed[code])]
    if named and 2 * len(named) >= len(parts):
        known = {code[:2] for code in listed if code.endswith("00")}
        levels = {c: level for c, level in by_code(rows).items() if c[:2] in known or c == _INDONESIA}
    else:
        levels = {
            code: level
            for code, label in rows.items()
            if (level := _level_by_name(label, area, listed.values(), last=code == list(rows)[-1]))
        }
        if len(parts) < 3 or len(levels) < 0.8 * len(parts):
            return {}
    provinces = [code for code, level in levels.items() if level == "province"]
    if len(provinces) == 1 and area == NATIONAL and _same_name(rows[provinces[0]], listed[_JAKARTA]):
        levels[provinces[0]] = "city"  # Tables of inflation list Jakarta as one of the cities.
    return levels


def _level_by_name(label: str, area: str, regions: Iterable[Region], *, last: bool) -> str | None:
    if name_key(label) in _NATION:
        return "national"
    stated, name = stated_level(label)
    near = [
        region
        for region in regions
        if region.level == "province" or (stated if area == NATIONAL else region.code[:2] == area[:2])
    ]
    found = {region.level for region in near if _same_name(label, region)}
    found = found or {stated or region.level for region in near if region.code == ALIASES.get(name)}
    # Without a word in front, a name that a regency shares with a city is the regency. In the table of a
    # province, a name that it shares with the province is the province only in the last row.
    first = "province" if area == NATIONAL or last else "regency"
    return next((option for option in (first, "regency", "city", "province") if option in found), None)


def _same_name(label: str, region: Region) -> bool:
    level, name = stated_level(label)
    return name_key(name) == name_key(region.name) and level in (None, region.level)


def totals(region: Region, rows: Mapping[str, str], levels: Mapping[str, str]) -> frozenset[str]:
    """Codes of the rows for the whole area of a dynamic table.

    That is the region whose office publishes the table, unless its neighbours stand beside it, and the one
    province above a list of regencies. A district or regency can have the name of the area it lies in, so a
    bare name is the total only in the last row, where BPS puts it.
    """
    tiers = Counter(_TIERS[level] for level in levels.values())
    # Where the rows are countries, Indonesia is one of them, and not the sum in the first or the last row.
    named = rows if levels else [*list(rows)[:1], *list(rows)[-1:]]
    whole = {code for code in named if name_key(rows[code]) in {*_NATION, "provinsi"}} | {_INDONESIA}
    if region.code != NATIONAL and tiers[1] == 1 and tiers[2]:
        whole |= {code for code, level in levels.items() if level == "province"}
    if tiers[_TIERS[region.level]] < 2:
        whole |= {
            code
            for code, label in rows.items()
            if code == region.code
            or (_same_name(label, region) and (stated_level(label)[0] or code == list(rows)[-1]))
        }
    return frozenset(whole)


def at_level(chosen: set[str] | None, levels: Mapping[str, str], wanted: str | None) -> set[str] | None:
    """The chosen rows, or all rows, that are of one level. None still means all rows."""
    if wanted is None:
        return chosen
    codes = {code for code, level in levels.items() if level in LEVELS[wanted]}
    if codes and chosen is not None and not codes & chosen:
        raise BpsError(
            "invalid_request",
            f"None of the chosen rows is of the level {wanted}.",
            "Leave out rows or level.",
        )
    if codes:
        return codes if chosen is None else codes & chosen
    counted = Counter(levels.values())
    raise BpsError(
        "invalid_request",
        f"This table has no rows that are known to be of the level {wanted}.",
        f"Its levels: {', '.join(f'{level} ({number})' for level, number in counted.items())}."
        if counted
        else "Leave level out. The rows are no regions, or they do not show which level they are.",
    )


def unplaced(rows: Mapping[str, str], levels: Mapping[str, str], own: Iterable[str]) -> list[str]:
    """A warning about rows that a choice of level leaves out although they may belong to it."""
    names = [
        label
        for code, label in rows.items()
        if code not in levels and code not in own and not is_total(label)
    ]
    if not names:
        return []
    return [f"Left out, because their level is not known: {_some(names)}. Check whether they belong to it."]


def _tiers(dataset: Dataset, rows: Iterable[list[Cell]]) -> set[int]:
    return {_TIERS[level] for row in rows if (level := dataset.levels.get(str(row[0])))}


def _named(tiers: set[int]) -> str:
    return ", ".join(_TIER_NAMES[tier] for tier in sorted(tiers))


def _is_whole(dataset: Dataset, row: list[Cell]) -> bool:
    """Whether the row is a sum over other rows: the area of the table itself, or a line called Jumlah."""
    code = str(row[0])
    return code in dataset.totals or dataset.levels.get(code) == "national" or is_total(str(row[1]))


def mixed_warning(levels: Mapping[str, str], own: Iterable[str] = ()) -> list[str]:
    tiers = {_TIERS[level] for code, level in levels.items() if code not in own and level != "national"}
    if len(tiers) < 2:
        return []
    return [
        f"Mixed levels: the rows hold {_named(tiers)}. Do not rank or add them together. Set level to get "
        "one of them."
    ]


def with_levels(dataset: Dataset) -> Dataset:
    """Name the level of every row where a table mixes levels, so that nobody ranks or adds them together."""
    old = _old_codes(dataset)
    if old:
        code, new = next(iter(old.items()))
        name = next(row[1] for row in dataset.rows if row[0] == code)
        text = (
            f"Old and new codes: {len(old)} region{'s' if len(old) > 1 else ''} stand here twice with "
            f"figures for the same time, such as {name} ({code} and {new}). Count each of them once."
        )
        dataset = replace(dataset, warnings=[text, *dataset.warnings])
    shown = {str(row[0]) for row in dataset.rows}
    mixed = mixed_warning({c: v for c, v in dataset.levels.items() if c in shown}, dataset.totals)
    if not mixed:
        # Tables of the census give the city and the regency of Malang the same name.
        parts = [row for row in dataset.rows if not _is_whole(dataset, row) and str(row[0]) not in old]
        mixed = _namesakes(dataset, parts)
        if not mixed or len(dataset.levels) < 2:
            return dataset
    return replace(
        dataset,
        columns=[*dataset.columns[:2], "level", *dataset.columns[2:]],
        rows=[[*row[:2], dataset.levels.get(str(row[0])), *row[2:]] for row in dataset.rows],
        warnings=[*mixed, *dataset.warnings],
    )


def _namesakes(dataset: Dataset, rows: Iterable[list[Cell]]) -> list[str]:
    return namesakes(((str(row[0]), str(row[1])) for row in rows), dataset.levels)


def _place(dataset: Dataset, row: list[Cell]) -> tuple[str, str] | None:
    level = dataset.levels.get(str(row[0]), "national")
    return None if _TIERS[level] not in (1, 2) else (level, name_key(stated_level(str(row[1]))[1]))


def _old_codes(dataset: Dataset) -> dict[str, str]:
    """Old to new codes of regions that have figures under both, as after the new provinces of 2022."""
    places = [dataset.columns.index(name) for name in dataset.measures]
    codes: dict[tuple[Cell, ...], set[str]] = {}
    for row in dataset.rows:
        place = _place(dataset, row)
        if place and any(row[column] is not None for column in places):
            others = (cell for column, cell in enumerate(row) if column > 1 and column not in places)
            codes.setdefault((*place, *others), set()).add(str(row[0]))
    return {old: max(both) for both in codes.values() for old in sorted(both) if old != max(both)}


def _once(dataset: Dataset, rows: list[list[Cell]], measure: int) -> tuple[list[list[Cell]], int]:
    """The rows without those that repeat a region under its old code, and the number of these regions."""
    groups: dict[tuple[object, ...], list[list[Cell]]] = {}
    for number, row in enumerate(rows):
        others = (cell for column, cell in enumerate(row) if column > 1 and column != measure)
        groups.setdefault((_place(dataset, row) or number, *others), []).append(row)
    once: list[list[Cell]] = []
    repeated = set()
    for (place, *_), group in groups.items():
        figures = [row for row in group if row[measure] is not None] or group[-1:]
        newest = {row[measure]: row for row in sorted(figures, key=lambda row: str(row[0]))}
        once += newest.values()
        if len(newest) < len(group):
            repeated.add(place)
    return once, len(repeated)


def ranked(dataset: Dataset, order: str) -> Dataset:
    """All rows by their figure. Only rows that differ in one thing can be ranked, such as in the region.

    A row is left out only if its name says that it holds the others. Everything left out is named, and rows
    that are not clearly of the same kind as the others stay in and are named too.
    """
    measure = _measure(dataset)
    if dataset.levels:
        whole = [row for row in dataset.rows if _is_whole(dataset, row) or _key(row[1]) in _AVERAGE]
    else:  # Indonesia can be one of the countries.
        whole = [row for row in dataset.rows if str(row[0]) in dataset.totals and _key(row[1]) not in _NATION]
    left = {id(row) for row in whole}
    parts = [row for row in dataset.rows if id(row) not in left]
    if not parts:
        whole, parts = [], dataset.rows
    tiers = _tiers(dataset, parts)
    if len(tiers) > 1:
        raise BpsError(
            "invalid_request",
            f"The rows mix {_named(tiers)}, so a ranking would be wrong.",
            f"Set level to one of {', '.join(LEVELS)}.",
        )
    place = _only_difference(dataset, parts, measure)
    out = [str(row[1]) for row in whole]
    if place > 1 or not dataset.levels:
        clear = _clear_totals({str(row[place]) for row in parts})
        out += [str(row[place]) for row in parts if str(row[place]) in clear]
        parts = [row for row in parts if str(row[place]) not in clear]
    names = dict.fromkeys(str(row[place]) for row in parts)
    unclear = [name for name in names if len(names) > 1 and _GROUP.match(_key(name))]
    unknown = dict.fromkeys(str(row[1]) for row in parts if str(row[0]) not in dataset.levels)
    parts, repeated = _once(dataset, parts, measure)
    figures = [(float(value), row) for row in parts if isinstance(value := row[measure], (int, float))]
    figures.sort(key=lambda entry: entry[0], reverse=order == "highest")
    empty = [row for row in parts if not isinstance(row[measure], (int, float))]
    text = f"Ranked by {dataset.columns[measure]}, {order} first: {len(figures)} rows with a figure."
    if empty:
        text += (
            f" {len(empty)} without a figure stand at the end and have no rank: "
            f"{_some(str(row[1]) for row in empty)}."
        )
    if repeated:
        text += f" Listed by BPS under an old and a new code, but counted once here: {repeated}."
    if out:
        text += f" Left out as totals: {', '.join(dict.fromkeys(out))}."
    if unclear:
        text += f" Still in the list, but they may stand for several others: {_some(unclear)}."
    if place == 1 and dataset.levels and unknown:
        text += f" Their level is not known: {_some(unknown)}."
    elif place == 1 and not dataset.levels:
        text += (
            " BPS can list a group beside its members here, such as ASEAN beside Malaysia or a sector above "
            f"its subsectors. Check that the rows are of one kind before you name the {order}."
        )
    return replace(
        dataset,
        rows=[*(row for _, row in figures), *empty],
        warnings=[text, *_namesakes(dataset, (row for _, row in figures)), *dataset.warnings],
    )


def _key(name: Cell) -> str:
    return " ".join(str(name).lower().split())


def _clear_totals(names: Iterable[str]) -> set[str]:
    """The names that say by themselves that they hold all the others. In doubt, none."""
    keys = {name: _key(name) for name in names}
    beside = set(keys.values())
    months = any(_PART_OF_YEAR.match(key) for key in beside)
    found = {
        name
        for name, key in keys.items()
        if _TOTAL.fullmatch(key)
        or (months and _YEAR.fullmatch(key))
        or ("+" in key and {part.strip() for part in key.split("+")} <= beside)  # Perkotaan + Perdesaan
    }
    rest = [key for name, key in keys.items() if name not in found]
    return found if len(rest) > 1 and not any(_RATE.search(key) for key in rest) else set()


def _measure(dataset: Dataset) -> int:
    if not dataset.measures:
        raise BpsError(
            "invalid_request",
            "The rows of this kind of table cannot be ranked.",
            "Leave sort out. Trade results already list the largest value first within a year, and cells of "
            "static tables are text.",
        )
    if len(dataset.measures) > 1:
        raise BpsError(
            "invalid_request",
            "A ranking needs one column of figures.",
            f"Set categories to one of these columns: {'; '.join(dataset.measures[:30])}.",
        )
    return dataset.columns.index(dataset.measures[0])


def _only_difference(dataset: Dataset, rows: list[list[Cell]], measure: int) -> int:
    """The one column in which the rows differ."""
    varying = {}
    for place, name in enumerate(dataset.columns):
        if place in (0, measure) or name == "rse":
            continue
        if place == 1:  # One region can stand under two codes, and two regions under one name.
            labels = {_place(dataset, row) or row[0]: row[1] for row in rows}
        else:
            labels = {row[place]: row[place] for row in rows}
        if len(labels) > 1:
            varying[place] = labels.values()
    if len(varying) > 1:
        shown = "; ".join(
            f"{dataset.columns[place]} ({_some(map(str, values))})" for place, values in varying.items()
        )
        raise BpsError(
            "invalid_request",
            f"The rows differ in more than one thing, so a ranking would mix them: {shown}.",
            "Choose one year with start_year and end_year, and one category and one period, or one row.",
        )
    return next(iter(varying), 1)


def _some(names: Iterable[str]) -> str:
    every = list(names)
    return ", ".join(every[:8]) + (f" and {len(every) - 8} more" if len(every) > 8 else "")

"""Census datasets. The figures of one area list that area and the level below it."""

from __future__ import annotations

from typing import Any

from .client import DAY, BpsClient, Reply
from .dataset import Dataset, Selection, choose, description, dimension, signals
from .errors import BpsError
from .models import Cell, DescribeResult, Source
from .provenance import source
from .ranking import at_level, by_code
from .refs import Ref
from .regions import NATIONAL, Region, resolve, shared_name
from .text import plain

_BASE = "/v1/api/interoperabilitas/datasource/sensus/id"
# The area list of these events answers with an error page. Their data accept the ids of this event.
_AREA_FALLBACK = "st2023"
_NO_UNIT = (
    "BPS sends no unit and no definition for census figures. Take the unit from the indicator name, and the "
    "definition from the census publication. Do not fill them in from memory."
)


def events(client: BpsClient) -> list[dict[str, Any]]:
    return client.page(f"{_BASE}/37", ttl=DAY).items


def datasets(client: BpsClient, event: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for topic in client.page(f"{_BASE}/38/kegiatan/{event}", ttl=DAY).items:
        found += client.page(f"{_BASE}/40/kegiatan/{event}/topik/{topic['id']}", ttl=DAY).items
    return found


def _dataset_title(client: BpsClient, ref: Ref) -> tuple[str, str]:
    names = {str(event["id"]): str(event["kegiatan"]) for event in events(client)}
    if ref.region not in names:
        raise BpsError("not_found", f"BPS has no census '{ref.region}'.", f"Known: {', '.join(names)}.")
    for entry in datasets(client, ref.region):
        if str(entry["id"]) == ref.id:
            return plain(entry["nama"]), names[ref.region]
    raise BpsError("not_found", f"BPS has no census dataset {ref}.", "Browse the census datasets again.")


def _area_id(client: BpsClient, event: str, region: Region) -> str:
    code = "0" if region.code == NATIONAL else region.code[:2] if region.level == "province" else region.code
    for source_event in (event, _AREA_FALLBACK):
        try:
            areas = client.page(f"{_BASE}/39/kegiatan/{source_event}", ttl=7 * DAY).items
        except BpsError as error:
            if error.kind != "blocked":
                raise
            continue
        for area in areas:
            if str(area.get("kode_mfd")) == code:
                return str(area["id"])
    raise BpsError("no_data", f"This census has no area {region.full_name}.", "Choose a larger area.")


def _answer(client: BpsClient, ref: Ref, region: Region) -> tuple[list[dict[str, Any]], Reply]:
    area_id = _area_id(client, ref.region, region)
    path = f"{_BASE}/41/kegiatan/{ref.region}/wilayah_sensus/{area_id}/dataset/{ref.id}"
    reply = client.get(path, ttl=DAY)
    data = reply.data.get("data")
    if isinstance(data, list) and len(data) > 1 and isinstance(data[1], dict):
        return data[1].get("data") or [], reply
    return [], reply


def _fetch(client: BpsClient, ref: Ref, area: str | None) -> tuple[list[dict[str, Any]], Reply, Region]:
    region = resolve(client, area or NATIONAL)
    rows, reply = _answer(client, ref, region)
    if not rows and region.level not in {"national", "province"}:
        # Asked for a regency, some datasets answer nothing, although the province lists that regency.
        listed, reply = _answer(client, ref, resolve(client, f"{region.code[:2]}00"))
        rows = [row for row in listed if str(row["kode_wilayah"]).startswith(region.code)]
    if not rows:
        raise BpsError(
            "no_data",
            f"BPS returned no figures of {ref} for {region.full_name}.",
            "Try the province or Indonesia. Report the gap; do not estimate.",
        )
    if any(not str(row["kode_wilayah"]).startswith(_prefix(region)) for row in rows):
        raise BpsError(
            "unexpected",
            f"BPS returned areas outside {region.full_name}, so the figures are withheld.",
            "Try another area.",
        )
    return rows, reply, region


def _prefix(region: Region) -> str:
    """How the codes of an area and its parts begin."""
    return "" if region.code == NATIONAL else region.code[:2] if region.level == "province" else region.code


def _categories(rows: list[dict[str, Any]]) -> list[tuple[int, str]]:
    found = []
    for number in range(1, 6):
        name = next(
            (plain(row.get(f"nama_kategori_{number}")) for row in rows if row.get(f"nama_kategori_{number}")),
            "",
        )
        if name:
            found.append((number, name))
    return found


def _indicators(rows: list[dict[str, Any]]) -> list[str]:
    return list(dict.fromkeys(plain(row.get("nama_indikator")) for row in rows))


def _source(ref: Ref, title: str, event: str, region: Region, reply: Reply, period: str) -> Source:
    return source(
        [reply],
        ref=str(ref),
        title=title,
        publisher="Badan Pusat Statistik",
        region=region.full_name,
        period=period,
        survey=event,
        page_url=f"https://sensus.bps.go.id/main/index/{ref.region}",
        cited_as=f"{title} [{event}]",
    )


def get(client: BpsClient, ref: Ref, selection: Selection) -> Dataset:
    title, event = _dataset_title(client, ref)
    rows, reply, region = _fetch(client, ref, selection.area)
    categories = _categories(rows)
    warnings = [_NO_UNIT, *shared_name(client, selection.area or NATIONAL)]
    levels = by_code(str(row["kode_wilayah"]) for row in rows)
    areas = choose(
        list(dict.fromkeys((str(row["kode_wilayah"]), str(row["nama_wilayah"])) for row in rows)),
        selection.rows,
        "row",
        warnings,
        levels,
    )
    areas = at_level(areas, levels, selection.level)
    items = [
        (item, item)
        for item in dict.fromkeys(
            plain(row.get(f"nama_item__kategori_{n}")) for n, _ in categories for row in rows
        )
        if item
    ]
    indicators = _indicators(rows)
    if len(indicators) > 1:
        items += [(name, name) for name in indicators]
    wanted = choose(items, selection.categories, "category", warnings)
    cells: list[list[Cell]] = []
    for row in rows:
        if areas is not None and str(row["kode_wilayah"]) not in areas:
            continue
        names = [plain(row.get(f"nama_item__kategori_{number}")) for number, _ in categories]
        if wanted is not None and not wanted.intersection([plain(row.get("nama_indikator")), *names]):
            continue
        value = row.get("nilai")
        cells.append(
            [
                str(row["kode_wilayah"]),
                str(row["nama_wilayah"]),
                *([plain(row.get("nama_indikator"))] if len(indicators) > 1 else []),
                *names,
                str(row.get("period") or ""),
                value if isinstance(value, (int, float)) else None,
            ]
        )
    cells.sort(key=lambda row: str(row[0]))
    seen: dict[tuple[Cell, ...], set[Cell]] = {}
    for cell in cells:
        seen.setdefault(tuple(cell[:-1]), set()).add(cell[-1])
    double = [labels for labels, values in seen.items() if len(values) > 1]
    period = ", ".join(sorted({str(row.get("period")) for row in rows}))
    if len(indicators) > 1:
        warnings.append(
            f"This dataset holds {len(indicators)} indicators, named in the column indicator. "
            "Do not add them up."
        )
    if double:
        shown = "; ".join(", ".join(str(part) for part in labels if part) for labels in double[:3])
        warnings.append(
            f"BPS sends more than one figure for the same labels, {len(double)} times: {shown}. The rows "
            "hold all of them. Do not choose one; compare with the page or a publication of this census."
        )
    return Dataset(
        title=title,
        columns=[
            "code",
            "area",
            *(["indicator"] if len(indicators) > 1 else []),
            *(name for _, name in categories),
            "period",
            "value",
        ],
        rows=cells,
        notes=[f"Indicator: {name}" for name in indicators],
        warnings=warnings + signals([title]),
        source=_source(ref, title, event, region, reply, period),
        measures=("value",),
        levels=levels,
        totals=frozenset({_prefix(region)}),
    )


def describe(client: BpsClient, ref: Ref, language: str) -> DescribeResult:
    title, event = _dataset_title(client, ref)
    rows, reply, region = _fetch(client, ref, None)
    period = ", ".join(sorted({str(row.get("period")) for row in rows}))
    dimensions = [
        dimension("area", list(dict.fromkeys(str(row["nama_wilayah"]) for row in rows))),
        *(
            dimension(
                name, list(dict.fromkeys(plain(row.get(f"nama_item__kategori_{number}")) for row in rows))
            )
            for number, name in _categories(rows)
        ),
    ]
    return description(
        title=title,
        kind=f"census dataset, {event}",
        years=[period],
        dimensions=dimensions,
        notes=[f"Indicator: {name}" for name in _indicators(rows)],
        warnings=[_NO_UNIT, *signals([title])],
        next_step="Get figures with area set to a province, regency or city. The level below it is included, "
        "so a province also lists its regencies.",
        source=_source(ref, title, event, region, reply, period),
    )

"""Finding things: full-text search, browsing by topic, and code lookups."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping
from typing import Any, Callable

from . import census, concepts, sdgs, trade, yearbook
from .client import DAY, HOUR, BpsClient, Page
from .errors import BpsError
from .models import Item, ListResult
from .refs import table_ref
from .regions import ALIASES, Region, all_regions, find_regions, resolve, without_place
from .text import bm25, plain, split_words

SEARCH_KINDS = {
    "table": "tablestatistic",
    "publication": "publication",
    "press_release": "pressrelease",
    "news": "news",
}
TOPICS = (
    *("subjects", "tables", "yearbook", "indicators", "census", "sdgs"),
    *("publications", "press_releases", "news", "infographics"),
)
_DOCUMENT_REFS = {"publication": "pub", "press_release": "brs", "news": "news"}
_DOCUMENTS = {
    "publication": ("publication", "pub_id"),
    "press_release": ("pressrelease", "brs_id"),
    "news": ("news", "news_id"),
}
_DOCUMENT_TOPICS = {"publications": "publication", "press_releases": "press_release", "news": "news"}
_NOT_FOUND = "Nothing found. Try fewer or more general Indonesian words, another region, or region 'all'."
_OTHER_CONCEPTS = (
    "No note is about '{text}'. These share some of its words but explain other indicators. Do not use their "
    "definitions for it."
)
_SIMILAR = (
    "BPS finds no table with all the words of '{query}'. Listed are the tables of this region with the most "
    "similar title or meaning. Possibly none fits: check title, unit and notes, and if none does, say that "
    "no table was found."
)
_NATIONAL_HINT = (
    "For figures of one province or regency, also search with region set to it: its own website often has "
    "newer or more detailed tables."
)
_REGIONAL_HINT = (
    "The head office often has a newer table with every province or regency: also search with region "
    "Indonesia."
)
# Words in a query that ask for something the search for tables does not cover, and where to look instead.
_ELSEWHERE = (
    (
        r"\bsensus\b|\bs[pt] ?20[12][03]\b|\blong form\b|\busaha pertanian\b|\bpetani gurem\b",
        "Results of the population and agricultural censuses are datasets of their own: browse the topic "
        "census.",
    ),
    (
        r"\b(?:kbli|kbki|klasifikasi baku|glosarium)\b",
        "The KBLI and KBKI classifications and the glossary of BPS cannot be read here, because that service "
        "of BPS was out of order when this was built. Take codes and definitions from the BPS publication on "
        "them, or say that they are missing. Do not list them from memory.",
    ),
)


# The search of BPS does not know that these mean the same.
_ABBREVIATIONS = {
    "pdrb": "Produk Domestik Regional Bruto",
    "pdb": "Produk Domestik Bruto",
    "ipm": "Indeks Pembangunan Manusia",
    "tpt": "Tingkat Pengangguran Terbuka",
    "tpak": "Tingkat Partisipasi Angkatan Kerja",
    "ihk": "Indeks Harga Konsumen",
    "ntp": "Nilai Tukar Petani",
    "rls": "Rata-rata Lama Sekolah",
    "hls": "Harapan Lama Sekolah",
    "uhh": "Umur Harapan Hidup",
    "ahh": "Angka Harapan Hidup",
    "ipg": "Indeks Pembangunan Gender",
    "ikg": "Indeks Ketimpangan Gender",
    "ump": "Upah Minimum Provinsi",
    "umr": "Upah Minimum Regional",
    "aps": "Angka Partisipasi Sekolah",
    "apm": "Angka Partisipasi Murni",
    "apk": "Angka Partisipasi Kasar",
    "pmtb": "Pembentukan Modal Tetap Bruto",
}


# Alone, these words match far too many tables to help.
_GENERAL_WORDS = {
    *("angka", "banyaknya", "data", "distribusi", "hasil", "indeks", "jumlah", "laju", "nilai"),
    *("perkembangan", "persentase", "proporsi", "rasio", "rata-rata", "statistik", "tabel", "tingkat"),
    "total",
}


def _spell_out(query: str) -> str:
    return " ".join(_ABBREVIATIONS.get(word.lower(), word) for word in query.split())


def _shorten(query: str, find: Callable[[str], Page]) -> tuple[str, Page | None]:
    """The most leading words of a query without results that do give results.

    BPS wants every word to match, so each word left out can only add results. That allows halving.
    """
    words = query.split()
    best: tuple[str, Page | None] = ("", None)
    low, high = 2 if words and words[0].lower() in _GENERAL_WORDS else 1, len(words) - 1
    while low <= high:
        middle = (low + high + 1) // 2
        shorter = " ".join(words[:middle])
        page = find(shorter)
        if page.items:
            best, low = (shorter, page), middle + 1
        else:
            high = middle - 1
    return best


def _without_region(client: BpsClient, query: str) -> tuple[str, str]:
    """The query without the province, regency or city it names, and that name as it was written."""
    names = {name.lower() for r in all_regions(client) for name in (r.name, r.full_name)} | set(ALIASES)
    words = query.split()
    for size in range(min(6, len(words)), 0, -1):
        for start in range(len(words) - size + 1):
            name = " ".join(words[start : start + size])
            if name.lower() in names and name.lower() != "indonesia":
                return " ".join(words[:start] + words[start + size :]), name
    return query, ""


def _similar(client: BpsClient, query: str, region: Region, size: int = 10) -> list[Item]:
    """The tables of one region that fit a query best when BPS, which wants every word, finds none.

    Two rankings are joined: similar titles, and the tables of the closest notes, which know everyday words.
    """
    path = f"/v1/api/list/model/tablestatistic/domain/{region.domain}"
    # About 27 requests for Indonesia, 22 for a large province. BPS gives at most 100 tables at once.
    rows = client.pages(path, {"perpage": 100}, ttl=7 * DAY).items
    tables = {str(table_ref(str(row["id"]), region.domain)): row for row in rows}
    titles = [
        Counter(split_words(f"{plain(row['title'])} {plain(row.get('subject'))}")) for row in tables.values()
    ]
    scored = sorted(zip(bm25(set(split_words(query)), titles), tables), key=lambda entry: -entry[0])
    by_title = [ref for score, ref in scored[:30] if score > 0]
    by_note = [ref for note in concepts.closest(query, 2) for ref in note.tables if ref in tables]
    votes: dict[str, float] = {}
    for ranking in (by_title, by_note):  # Reciprocal rank fusion, with its usual constant.
        for place, ref in enumerate(ranking, 1):
            votes[ref] = votes.get(ref, 0) + 1 / (60 + place)
    return [_table(tables[ref], region) for ref in sorted(votes, key=lambda ref: -votes[ref])[:size]]


def _table(row: Mapping[str, Any], region: Region) -> Item:
    span = [f"{row['oldest_period']}-{row['latest_period']}"] if row.get("latest_period") else []
    updated = f"updated {str(row.get('last_update') or '')[:10]}"
    detail = " | ".join([*span, plain(row.get("subject")), updated])
    return _item(table_ref(str(row["id"]), region.domain), row["title"], detail)


def _item(ref: object, title: object, detail: str, url: object = None) -> Item:
    return {
        "ref": str(ref) if ref else None,
        "title": plain(title),
        "detail": detail,
        "url": str(url) if url else None,
    }


def _listing(
    items: list[Item],
    page: int,
    pages: int,
    total: int,
    warnings: list[str] | None = None,
    hint: str | None = None,
) -> ListResult:
    more = page < pages
    return {
        "items": items,
        "page": page,
        "pages": pages,
        "total": total,
        "truncated": more,
        "next_step": " ".join(
            part for part in (f"More results: ask again with page {page + 1}." if more else "", hint) if part
        )
        or None,
        "warnings": warnings or [],
    }


def search(
    client: BpsClient,
    query: str,
    *,
    kind: str = "table",
    region: str = "Indonesia",
    page: int = 1,
    released_from: str | None = None,
    released_to: str | None = None,
) -> ListResult:
    """Full-text search of one kind of material, in one region or in all of them."""
    everywhere = region.strip().lower() in {"all", "semua"}
    area = None if everywhere else resolve(client, region)
    scope = f"/domain/{area.domain}" if area else ""
    path = f"/v1/searching/content{scope}/model/{SEARCH_KINDS[kind]}"
    options = {"page": page, "from": released_from, "to": released_to}

    def find(words: str) -> Page:
        return client.page(path, {"keyword": words, **options}, ttl=HOUR)

    found = find(query)
    if not found.items and area and kind in _DOCUMENTS and not (released_from or released_to):
        # The search of BPS leaves out the publications of its regional offices; their lists have them.
        listed = _documents(client, kind, area, query, None, page)
        if listed["items"]:
            return listed
    warnings = [advice for pattern, advice in _ELSEWHERE if re.search(pattern, query, re.IGNORECASE)]
    used = query
    spelled_out = _spell_out(query)
    if spelled_out != query and found.items:
        warnings.append(f"BPS matches words literally. Main tables may be listed under '{spelled_out}'.")
    elif not found.items and page == 1:
        topic, named = _without_region(client, spelled_out)
        if named and area and area.level == "national":
            warnings.append(f"Search again with region '{named}' to see the tables of its own website.")
        other = find(topic) if topic and topic != query else None
        if (other is None or not other.items) and area and kind == "table":
            similar = _similar(client, topic, area)
            if similar:
                warnings.insert(0, _SIMILAR.format(query=topic))
                return _listing(similar, 1, 1, len(similar), warnings, hint=_table_hint(area))
        elif other is None or not other.items:
            topic, other = _shorten(topic, find)
        if other is not None and other.items:
            used, found = topic, other
            warnings.insert(0, f"Nothing matched '{query}', so these are the results for '{used}'.")
    names = {entry.code: entry.full_name for entry in all_regions(client)}
    items = []
    for row in found.items:
        owner = str(row["domain"])
        ref = (
            table_ref(str(row["id"]), owner)
            if kind == "table"
            else f"{_DOCUMENT_REFS[kind]}:{owner}:{row['id']}"
        )
        date = str(row.get("updated") or row.get("released") or "")[:10]
        when = f"{'updated' if row.get('updated') else 'released'} {date}" if date else "no date"
        parts = [names.get(owner, owner), when]
        snippet = plain(row.get("body"))
        detail = " | ".join(parts) + (f" | {snippet[:200]}" if snippet else "")
        # The address BPS gives for yearbook tables opens an error page, because it lacks the year.
        items.append(_item(ref, row["title"], detail, None if "simdasi" in str(ref) else row.get("url")))
    if not items:
        return _listing([], page, 0, 0, warnings, hint=_NOT_FOUND)
    hint = _table_hint(area) if kind == "table" else ""
    listing = _listing(items, found.page, found.pages, found.total, warnings, hint=hint)
    if used != query and listing["truncated"]:
        listing["next_step"] = f"More results: search for '{used}' with page {found.page + 1}. {hint}"
    return listing


def _table_hint(area: Region | None) -> str:
    hint = "Describe a table before using its figures."
    if area is None:
        return hint
    return f"{hint} {_NATIONAL_HINT if area.level == 'national' else _REGIONAL_HINT}"


def browse(
    client: BpsClient,
    topic: str,
    *,
    region: str = "Indonesia",
    within: str | None = None,
    year: int | None = None,
    page: int = 1,
) -> ListResult:
    """Walk through what BPS offers when the right search words are not known."""
    if topic == "subjects":
        rows = _subjects(client, resolve(client, region))
        items = [
            _item(
                None,
                row["title"],
                f"subject id {row['sub_id']} | {plain(row['subcat'])} | {row.get('ntabel') or 0} tables",
            )
            for row in rows
        ]
        return _listing(
            items,
            1,
            1,
            len(items),
            hint="Browse 'tables' with within set to a subject id or its exact title.",
        )
    if topic == "tables":
        return _subject_tables(client, resolve(client, region), within, page)
    if topic == "yearbook":
        return _yearbook(client, resolve(client, region), within, page)
    if topic in _DOCUMENT_TOPICS:
        return _documents(client, _DOCUMENT_TOPICS[topic], resolve(client, region), within, year, page)
    if topic == "indicators":
        return _indicators(client, resolve(client, region), page)
    if topic == "infographics":
        return _infographics(client, resolve(client, region), within, page)
    if topic == "census":
        return _census(client, within)
    return _sdgs(client, within, page)


def _subjects(client: BpsClient, region: Region) -> list[dict[str, Any]]:
    return client.pages(f"/v1/api/list/model/subjectcsa/domain/{region.domain}").items


def _subject_tables(client: BpsClient, region: Region, subject: str | None, page: int) -> ListResult:
    if subject and not subject.isdigit():
        named = [
            row for row in _subjects(client, region) if row["title"].casefold() == subject.strip().casefold()
        ]
        if len(named) != 1:
            raise BpsError(
                "invalid_request", f"There is no subject '{subject}'.", "Browse 'subjects' to get the ids."
            )
        subject = str(named[0]["sub_id"])
    found = client.page(
        f"/v1/api/list/model/tablestatistic/domain/{region.domain}", {"subject": subject, "page": page}
    )
    items = [_table(row, region) for row in found.items]
    return _listing(items, found.page, found.pages, found.total, hint=None if items else _NOT_FOUND)


def _yearbook(client: BpsClient, region: Region, words: str | None, page: int, size: int = 30) -> ListResult:
    needles = (words or "").lower().split()
    rows = [
        row
        for row in yearbook.tables(client, region)
        if all(
            word in f"{plain(row['judul'])} {plain(row.get('subject'))} {plain(row.get('bab'))}".lower()
            for word in needles
        )
    ]
    start = (page - 1) * size
    items = []
    for row in rows[start : start + size]:
        years = [int(year) for year in row.get("ketersediaan_tahun") or []]
        span = f"{min(years)}-{max(years)}" if years else "no years"
        items.append(
            _item(
                f"simdasi:{region.code}:{row['id_tabel']}",
                row["judul"],
                f"{span} | {plain(row.get('subject'))}",
            )
        )
    return _listing(items, page, -(-len(rows) // size), len(rows), hint=None if items else _NOT_FOUND)


def _documents(
    client: BpsClient, kind: str, region: Region, words: str | None, year: int | None, page: int
) -> ListResult:
    model, key = _DOCUMENTS[kind]
    query: Mapping[str, object] = {"keyword": words, "year": year, "page": page}
    found = client.page(f"/v1/api/list/model/{model}/domain/{region.domain}", query, ttl=HOUR)
    items = [
        _item(
            f"{_DOCUMENT_REFS[kind]}:{region.domain}:{row[key]}",
            row["title"],
            f"{region.full_name} | released {row.get('rl_date')}",
        )
        for row in found.items
    ]
    return _listing(items, found.page, found.pages, found.total, hint=None if items else _NOT_FOUND)


def _indicators(client: BpsClient, region: Region, page: int) -> ListResult:
    if region.level not in ("national", "province"):
        raise BpsError(
            "no_data",
            "BPS lists headline indicators only for Indonesia and the provinces.",
            "Search the tables of this region instead.",
        )
    found = client.page(f"/v1/api/list/model/indicators/domain/{region.domain}", {"page": page}, ttl=HOUR)
    items = []
    for row in found.items:
        value = f"{row.get('value')} {plain(row.get('unit')) or '(BPS gives no unit)'}"
        parts = [value, plain(row.get("periode")), plain(row.get("data_source"))]
        ref = table_ref(str(row.get("hash_id")), region.domain)
        items.append(_item(ref, row["title"], " | ".join(part for part in parts if part)))
    hint = "Values here are rounded headlines. Get the table behind the ref before using a figure."
    return _listing(items, found.page, found.pages, found.total, hint=hint if items else _NOT_FOUND)


def _infographics(client: BpsClient, region: Region, words: str | None, page: int) -> ListResult:
    path = f"/v1/api/list/model/infographic/domain/{region.domain}"
    found = client.page(path, {"keyword": words, "page": page}, ttl=HOUR)
    items = [
        _item(
            None,
            row["title"],
            f"{region.full_name} | {row.get('date') or 'no date given'}",
            f"{region.website}/id/infographic?id={row['inf_id']}",
        )
        for row in found.items
    ]
    hint = "Infographics are pictures. Take figures from a table or a press release."
    return _listing(items, found.page, found.pages, found.total, hint=hint if items else _NOT_FOUND)


def _census(client: BpsClient, event: str | None) -> ListResult:
    known = {str(row["id"]): row for row in census.events(client)}
    if not event:
        items = [
            _item(None, row["kegiatan"], f"census id {name} | {row['tahun_kegiatan']}")
            for name, row in known.items()
        ]
        return _listing(items, 1, 1, len(items), hint="Browse 'census' again with within set to a census id.")
    if event not in known:
        raise BpsError("not_found", f"BPS has no census '{event}'.", f"Known census ids: {', '.join(known)}.")
    items = [
        _item(f"census:{event}:{row['id']}", row["nama"], plain(row.get("topik")))
        for row in census.datasets(client, event)
    ]
    return _listing(items, 1, 1, len(items), hint="Give an area when getting census figures.")


def _sdgs(client: BpsClient, goal: str | None, page: int) -> ListResult:
    if not goal:
        items = [
            _item(None, row["name"], f"goal {row['number']} | {plain(row['description'])}")
            for row in sdgs.goals(client)
        ]
        return _listing(
            items, 1, 1, len(items), hint="Browse 'sdgs' again with within set to a goal number or a word."
        )
    # This service counts pages from 0, unlike the rest of the WebAPI and its own documentation. Its order is
    # not stable, so small pages repeat some datasets and miss others. Every goal fits in a page of this size.
    query: dict[str, object] = {"page[number]": page - 1, "page[size]": 100}
    query["filters[goal_id]" if goal.isdigit() else "filters[name]"] = goal
    rows, pages, total = sdgs.datasets(client, query)
    items = []
    for row in rows:
        numbers = {str(entry["sdgsIndicator"]["number"]) for entry in row.get("sdgsIndicators") or []}
        items.append(_item(f"sdgs:{row['id']}", row["name"], f"indicator {', '.join(sorted(numbers))}"))
    return _listing(items, page, pages, total, hint=None if items else _NOT_FOUND)


def lookup(client: BpsClient, kind: str, text: str) -> ListResult:
    """Codes of regions, goods, ports and countries, and notes on what indicators mean."""
    if kind == "concept":
        text = _subject(client, text)
        found = concepts.find(text)
        hint = (
            "Open a note by its ref. It also names the main national tables."
            if found
            else "Try the name that BPS uses for the indicator."
        )
        warnings = [] if not found or concepts.explained(text) else [_OTHER_CONCEPTS.format(text=text)]
        return _listing(found, 1, 1, len(found), warnings, hint=hint)
    if kind == "region":
        regions = find_regions(client, text)
        if not regions:
            resolve(client, text)  # Raises with suggestions.
        items = [
            _item(None, region.full_name, f"code {region.code} | {region.website}") for region in regions
        ]
        return _listing(items[:50], 1, 1, len(items))
    if kind == "hs":
        return _goods(client, text)
    # The keyword of BPS looks at names only, and repeats some entries, so the whole list is matched here.
    needle = (trade.official_name(text) if kind == "country" else text).strip().casefold()
    rows = client.pages(f"/v1/api/list/model/{kind}", {"limit": 100}, ttl=7 * DAY).items
    items = [
        _item(None, row[kind], " | ".join(filter(None, [f"code {code}", plain(row.get("prov"))])))
        for code, row in {str(row["id"]): row for row in rows}.items()
        if needle in f"{row[kind]} | {row.get('prov') or ''}".casefold()
    ]
    warnings = trade.unclear_country(text) if kind == "country" else []
    return _listing(items[:50], 1, 1, len(items), warnings, hint=None if items else _NOT_FOUND)


def _subject(client: BpsClient, text: str) -> str:
    """What a concept lookup is about. The notes work without a key, so without one the text stays."""
    try:
        return without_place(client, text) or text
    except BpsError:
        return text


def _goods(client: BpsClient, text: str) -> ListResult:
    rows, edition = trade.goods(client, text)
    items = [_item(None, row["text"], f"code {row['id']} | {edition}") for row in rows]
    if text.isdigit() and len(text) == 2 and items:
        hint = f"For the codes in this chapter look up a heading, e.g. {text}01, or a word in English."
        return _listing(items, 1, 1, len(items), hint=hint)
    warnings = ["Chapter names are in Indonesian and full codes in English; try both languages."]
    if items:
        warnings.append(f"Only the newest edition, {edition}, is listed. Older data may use older codes.")
    return _listing(items[:80], 1, 1, len(items), warnings, hint=None if items else _NOT_FOUND)

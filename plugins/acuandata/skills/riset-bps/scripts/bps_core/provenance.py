"""The record that travels with every figure, and the citation built from it."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta, timezone

from . import ATTRIBUTION
from .client import Reply
from .models import Source

WIB = timezone(timedelta(hours=7), "WIB")
_MONTHS = (
    *("Januari", "Februari", "Maret", "April", "Mei", "Juni"),
    *("Juli", "Agustus", "September", "Oktober", "November", "Desember"),
)


def moment(timestamp: float) -> datetime:
    return datetime.fromtimestamp(timestamp, WIB)


def long_date(when: datetime) -> str:
    return f"{when.day} {_MONTHS[when.month - 1]} {when.year}"


def citation(publisher: str, title: str, year: str, page_url: str, accessed: datetime) -> str:
    """APA 7 pattern for a web page that changes over time, in Indonesian."""
    return f"{publisher}. ({year}). {title.rstrip('.')}. Diakses {long_date(accessed)}, dari {page_url}"


def document_citation(
    publisher: str, title: str, released: str | None, page_url: str, *, kind: str, catalog: str | None
) -> str:
    """APA 7 pattern for a document that stays as it was released, in Indonesian."""
    name = title.rstrip(".")
    if not released:
        return f"{publisher}. (t.t.). {name}. {page_url}"
    if kind == "pub":
        return (
            f"{publisher}. ({released[:4]}). {name}{f' (Katalog {catalog})' if catalog else ''}. {page_url}"
        )
    day = datetime.strptime(released, "%Y-%m-%d")
    form = " [Berita resmi statistik]" if kind == "brs" else ""
    return f"{publisher}. ({day.year}, {day.day} {_MONTHS[day.month - 1]}). {name}{form}. {page_url}"


def _ris(kind: str, fields: Sequence[tuple[str, str | None]]) -> str:
    """One entry in the RIS format, which Mendeley, Zotero and EndNote import."""
    lines = [f"TY  - {kind}", *(f"{tag}  - {' '.join(value.split())}" for tag, value in fields if value)]
    return "\r\n".join([*lines, "ER  - ", ""])


def _author(publisher: str) -> str:
    # The comma keeps the name of an office in one piece. EndNote would make it "Statistik, B. P."
    return publisher + ","


def table_ris(of: Source) -> str:
    year = (of["last_updated"] or "")[:4]
    census = of["ref"].startswith("census:")
    day = datetime.fromisoformat(of["accessed_at"])
    return _ris(
        "ELEC",
        (
            ("AU", _author(of["publisher"])),
            ("PY", year if year.isdigit() else None),
            ("TI", f"{of['title']} [{of['survey']}]" if census else of["title"]),
            ("UR", of["page_url"]),
            ("Y2", f"{day:%Y/%m/%d}/"),
            ("LA", "id"),
            (
                "N1",
                f"Diakses {long_date(day)}. Periode data: {of['period']}. "
                + (f"Satuan: {of['unit']}. " if of["unit"] else "")
                + f"Ref AcuanData: {of['ref']}",
            ),
        ),
    )


def document_ris(
    publisher: str, title: str, released: str | None, page_url: str, *, kind: str, catalog: str | None
) -> str:
    return _ris(
        "ELEC" if kind == "news" else "RPRT",
        (
            ("AU", _author(publisher)),
            ("PY", released[:4] if released else None),
            ("DA", released.replace("-", "/") + "/" if released else None),
            ("TI", title),
            ("M3", "Berita resmi statistik" if kind == "brs" else None),
            ("PB", None if kind == "news" else publisher),
            ("UR", page_url),
            ("LA", "id"),
            ("N1", f"Katalog {catalog}" if catalog else None),
        ),
    )


def source(
    replies: Sequence[Reply],
    *,
    ref: str,
    title: str,
    publisher: str,
    region: str,
    period: str,
    page_url: str,
    unit: str | None = None,
    survey: str | None = None,
    last_updated: str | None = None,
    cited_as: str | None = None,
) -> Source:
    # With several answers the oldest one counts, so the access date never looks fresher than the data.
    accessed = moment(min(reply.fetched_at for reply in replies))
    year = (last_updated or "")[:4]
    return {
        "ref": ref,
        "title": title,
        "publisher": publisher,
        "region": region,
        "period": period,
        "unit": unit or None,
        "survey": survey or None,
        "page_url": page_url,
        "api_urls": list(dict.fromkeys(reply.url for reply in replies)),
        "last_updated": last_updated or None,
        "accessed_at": accessed.isoformat(timespec="seconds"),
        "from_cache": any(reply.from_cache for reply in replies),
        "citation": citation(
            publisher, cited_as or title, year if year.isdigit() else "t.t.", page_url, accessed
        ),
        "attribution": ATTRIBUTION,
    }

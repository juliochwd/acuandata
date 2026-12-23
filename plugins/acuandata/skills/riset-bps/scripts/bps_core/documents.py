"""Publications, press releases and news items."""

from __future__ import annotations

from .client import HOUR, BpsClient
from .errors import BpsError
from .models import DocumentResult
from .provenance import document_citation, document_ris, source
from .refs import Ref, page_url
from .regions import resolve
from .text import paragraphs, plain

_MODELS = {"pub": "publication", "brs": "pressrelease", "news": "news"}
_NAMES = {"pub": "publication", "brs": "press release", "news": "news item"}
_TEMPORARY = "download_url is a temporary private link. Never cite or share it; cite source.page_url."
_FIGURES = (
    "Figures in running text can differ from the tables. Take numbers from a table, or from the document "
    "itself with its page number."
)


def get(client: BpsClient, ref: Ref, *, with_download: bool = False) -> DocumentResult:
    path = f"/v1/api/view/domain/{ref.region}/model/{_MODELS[ref.kind]}/lang/ind/id/{ref.id}"
    reply = client.get(path, ttl=HOUR)
    record = reply.data.get("data")
    if not isinstance(record, dict) or not record.get("title"):
        raise BpsError("not_found", f"BPS has no document {ref}.", "Search again and use a returned ref.")
    region = resolve(client, ref.region)
    title = plain(record["title"])
    released = str(record.get("rl_date") or "")[:10] or None
    download = str(record.get("pdf") or "") or None
    related = [
        f"{ref.kind}:{ref.region}:{entry[key]} | {plain(entry.get('title'))}"
        for entry in (record.get("related") or [])[:10]
        for key in ("pub_id", "brs_id", "news_id")
        if entry.get(key)
    ]
    address = page_url(ref, region, title, released=released)
    catalog = plain(record.get("kat_no")) or None
    record_of_source = source(
        [reply],
        ref=str(ref),
        title=title,
        publisher=region.publisher,
        region=region.full_name,
        period=f"released {released}",
        page_url=address,
        last_updated=released,
    )
    cited = (region.publisher, title, released, address)
    record_of_source["citation"] = document_citation(*cited, kind=ref.kind, catalog=catalog)
    return {
        "title": title,
        "kind": _NAMES[ref.kind],
        "summary": paragraphs(record.get("abstract") or record.get("news"))[:6000],
        "released": released,
        "catalog_number": catalog,
        "publication_number": plain(record.get("pub_no")) or None,
        "issn": plain(record.get("issn")) or None,
        "file_size": plain(record.get("size")) or None,
        "download_url": download if with_download else None,
        "related": related,
        "warnings": [_FIGURES, *([_TEMPORARY] if with_download and download else [])],
        "ris": document_ris(*cited, kind=ref.kind, catalog=catalog),
        "source": record_of_source,
    }

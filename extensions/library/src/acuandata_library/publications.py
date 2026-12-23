"""Adding BPS publications: the text of a PDF, page by page, without its tables."""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlsplit

from . import net
from .errors import LibraryError

MAX_BYTES = 200 * 1024 * 1024
# What BPS prints on the page with the publication data, or on the first page of a press release.
_PUBLISHER = re.compile(r"(?:Badan|Biro)\s+Pusat\s+Statistik|BPS[-–\s]+Statistics", re.IGNORECASE)
_CATALOGUE = re.compile(
    r"\b(?:Katalog|Catalog(?:ue)?|No(?:mor|\.)\s+Publikasi|Publication\s+Number|Berita\s+Resmi\s+Statistik)\b",
    re.IGNORECASE,
)
_FIRST_PAGES = 10
_NUMBER = re.compile(r"[-+]?\d[\d.,]*%?")


class Added(NamedTuple):
    title: str
    pages_with_text: int
    pages: int


def fetch(url: str, target: Path) -> None:
    """Download a PDF from BPS, such as the temporary link that bps_get_document gives."""
    try:
        net.download(url, target, allowed=_is_bps, limit=MAX_BYTES, timeout=120)
    except net.RefusedAddress:
        raise LibraryError(
            "Only files from https://...bps.go.id are downloaded.",
            "Give the download_url from bps_get_document. Only the user can add a file of their own, by "
            "running this in a terminal: acuandata-library add FILE --title TITLE --citation CITATION",
        ) from None
    except net.TooLarge:
        raise LibraryError(
            "The PDF is larger than 200 MB.", "Split it and add the parts separately."
        ) from None
    except OSError as error:
        raise LibraryError(
            f"The PDF could not be downloaded ({error}).",
            "The link may have expired. Ask bps_get_document for a new one.",
        ) from None


def _is_bps(host: str) -> bool:
    return host == "bps.go.id" or host.endswith(".bps.go.id")


def add(
    pdf: Path, folder: Path, *, title: str, source: str, ref: str | None = None, downloaded: bool = False
) -> Added:
    """Store the readable text of a PDF. The same title replaces the earlier text.

    The text can be sent to OpenRouter. A file that was not downloaded from BPS must therefore carry the
    publication data of BPS, and the command line asks the person before it calls this.
    """
    from pypdf import PdfReader
    from pypdf.errors import DependencyError, PyPdfError

    title = " ".join(title.split())
    if not title:
        raise LibraryError("The publication has no title.", "Give the title as printed on its cover.")
    if not any(_is_bps(urlsplit(url).hostname or "") for url in re.findall(r"https://\S+", source)):
        raise LibraryError(
            "The source has no address at bps.go.id.",
            "Give the citation from bps_get_document, so that passages can be cited.",
        )
    if not pdf.is_file():
        raise LibraryError(f"There is no file {pdf}.", "Give the full path of the PDF.")
    if pdf.stat().st_size > MAX_BYTES:
        raise LibraryError("The PDF is larger than 200 MB.", "Split it and add the parts separately.")
    try:
        reader = PdfReader(pdf)
        texts = [page.extract_text() or "" for page in reader.pages]
    except (PyPdfError, DependencyError, ValueError, KeyError, OSError, RecursionError) as error:
        raise LibraryError(
            f"The PDF cannot be read ({type(error).__name__}).", "Download it again, or use another edition."
        ) from error
    pages = [(number, clean(text)) for number, text in enumerate(texts, 1)]
    kept = [(number, text) for number, text in _without_running_lines(pages) if text]
    if not kept:
        raise LibraryError(
            "The PDF holds no readable text, only images.", "Use an edition with selectable text."
        )
    if not downloaded and not any(
        _PUBLISHER.search(text) and _CATALOGUE.search(text) for text in texts[:_FIRST_PAGES]
    ):
        raise LibraryError(
            "This PDF does not show that BPS published it: its first pages hold no page with the name of BPS "
            "and a catalogue or publication number.",
            "Give the download_url from bps_get_document instead of a file.",
        )
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = _file(folder, title)
    temporary = target.with_suffix(f".{os.getpid()}.tmp")
    record = {"title": title, "ref": ref, "source": source.strip(), "pages": kept}
    temporary.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    temporary.replace(target)
    return Added(title, len(kept), len(pages))


def remove(folder: Path, title: str) -> None:
    file = _file(folder, " ".join(title.split()))
    if not file.is_file():
        raise LibraryError(f"There is no publication called {title!r}.", "Copy the title from the status.")
    file.unlink()


def _file(folder: Path, title: str) -> Path:
    name = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:80]
    return folder / f"{name}-{hashlib.sha256(title.encode()).hexdigest()[:8]}.json"


def clean(text: str) -> str:
    """Running text of a page. Lines of tables are dropped: figures must come from the BPS API."""
    kept: list[str] = []
    for raw in text.splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        if not line:
            if kept and kept[-1]:
                kept.append("")
            continue
        parts = line.split(" ")
        numbers = sum(
            bool(_NUMBER.fullmatch(part.strip("()*"))) or part in {"-", "–", "..."} for part in parts
        )
        if numbers and numbers * 3 >= len(parts):
            continue
        kept.append(line)
    joined = "\n".join(kept)
    joined = re.sub(r"(\w)-\n([a-z])", r"\1\2", joined)
    joined = re.sub(r"(?<=[a-z,;])\n(?=[a-z(])", " ", joined)
    return joined.strip()


def _without_running_lines(pages: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Leave out headers and footers: short lines that return on many pages."""
    seen: dict[str, int] = {}
    for _, text in pages:
        for line in set(text.splitlines()):
            if line and len(line) < 100:
                key = re.sub(r"\d+", "#", line)
                seen[key] = seen.get(key, 0) + 1
    often = max(5, len(pages) // 10)
    return [
        (
            number,
            "\n".join(
                line for line in text.splitlines() if seen.get(re.sub(r"\d+", "#", line), 0) < often
            ).strip(),
        )
        for number, text in pages
    ]

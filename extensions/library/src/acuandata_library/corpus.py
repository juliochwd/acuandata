"""Turning knowledge files and publications into passages and a graph of concepts, without any language model.

A knowledge file is Markdown. Each `##` heading is one concept, and these labelled lines below it are read:

    Istilah lain: TPT; pengangguran         other names, also everyday words
    Terkait: Angkatan Kerja                 headings of related concepts
    Tabel: var:0000:543                     tables that hold the figures
    Sumber: https://... (2026-12-23)        where the text comes from
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from .errors import LibraryError

PASSAGE_CHARS = 1200
_LABELS = {"istilah lain": "aliases", "terkait": "related", "tabel": "tables", "sumber": "sources"}
_LABEL = re.compile(
    r"^\s*(?:[-*]\s+)?(?:\*\*|_)?(istilah lain|terkait|tabel|sumber)(?:\*\*|_)?\s*:\s*(?:\*\*|_)?\s*(.+)$",
    re.I,
)
_TABLE_REF = re.compile(r"\b(?:var|static|simdasi|census|sdgs):[\w:+/=.-]+")
_URL = re.compile(r"https?://[^\s<>()\"'|]+")
_WORDS = re.compile(r"[^\W\d_]{2,}")


@dataclass(frozen=True)
class Passage:
    """A piece of text that fits the embedding model, with everything needed to cite it."""

    id: str
    document: str
    heading: str
    text: str
    sources: tuple[str, ...]
    concept: str | None = None
    tables: tuple[str, ...] = ()
    page: int | None = None
    ref: str | None = None

    @property
    def indexed(self) -> str:
        """The text with its context, so that a passage is found even if it does not name its subject."""
        return f"{self.heading}\n{self.text}"


@dataclass
class Concept:
    name: str
    document: str
    aliases: list[str] = field(default_factory=list)
    related: list[str] = field(default_factory=list)
    tables: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    passages: list[str] = field(default_factory=list)
    summary: str = ""


@dataclass
class Corpus:
    passages: list[Passage] = field(default_factory=list)
    concepts: list[Concept] = field(default_factory=list)


def read_knowledge(folders: Iterable[Path]) -> Corpus:
    """Read every Markdown file below the folders, in a stable order."""
    corpus = Corpus()
    for folder in folders:
        for file in knowledge_files(folder):
            _read_file(corpus, file, file.relative_to(folder).as_posix())
    return corpus


def knowledge_files(folder: Path) -> list[Path]:
    """The Markdown files below the folder. A README describes the folder, so it is not knowledge."""
    return [file for file in sorted(folder.rglob("*.md")) if file.name.lower() != "readme.md"]


def read_publications(folder: Path) -> list[Passage]:
    """Read the publications that were added earlier. Each is one JSON file with its text by page."""
    passages: list[Passage] = []
    for file in sorted(folder.glob("*.json")):
        try:
            record = json.loads(file.read_text(encoding="utf-8"))
            title, pages = str(record["title"]), record["pages"]
            sources = (str(record["source"]),)
            ref = record.get("ref")
            for number, text in pages:
                for part in split(str(text)):
                    passages.append(
                        Passage(
                            id=_id(file.stem, str(number), part),
                            document=title,
                            heading=title,
                            text=part,
                            sources=sources,
                            page=int(number),
                            ref=str(ref) if ref else None,
                        )
                    )
        except (ValueError, KeyError, TypeError) as error:
            raise LibraryError(
                f"The stored publication {file.name} cannot be read.", "Remove it and add the PDF again."
            ) from error
    return passages


def _read_file(corpus: Corpus, file: Path, name: str) -> None:
    text = file.read_text(encoding="utf-8")
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    title = next((match[1].strip() for match in re.finditer(r"^#\s+(.+)$", text, re.M)), file.stem)
    for heading, body in _sections(text):
        concept = Concept(name=heading or title, document=name)
        kept: list[str] = []
        for line in body.splitlines():
            match = _LABEL.match(line)
            if match:
                _label(concept, _LABELS[match[1].lower()], match[2])
            else:
                kept.append(line)
        content = "\n".join(kept).strip()
        # Links inside the text count as sources as well.
        links = (url.rstrip(".,;:") for url in _URL.findall(content))
        concept.sources += [url for url in dict.fromkeys(links) if url not in concept.sources]
        for trail, part in _parts(content):
            shown = " > ".join([title, *([heading] if heading else []), *trail])
            passage = Passage(
                id=_id(name, shown, part),
                document=name,
                heading=shown,
                text=part,
                sources=tuple(concept.sources),
                concept=heading or None,
                tables=tuple(concept.tables),
            )
            corpus.passages.append(passage)
            concept.passages.append(passage.id)
        if heading and concept.passages:
            first = next(p for p in corpus.passages if p.id == concept.passages[0])
            concept.summary = first.text[:400]
            corpus.concepts.append(concept)


def _label(concept: Concept, label: str, value: str) -> None:
    if label == "tables":
        found = _TABLE_REF.findall(value)
    elif label == "sources":
        found = [value.strip()]
    else:
        found = [part.strip(" .`*_") for part in value.split(";")]
    getattr(concept, label).extend(part for part in found if part)


def _sections(text: str) -> Iterator[tuple[str, str]]:
    """`##` sections. Text before the first one comes with an empty heading."""
    parts = re.split(r"^##\s+(.+)$", text, flags=re.M)
    lead = re.sub(r"^#\s+.+$", "", parts[0], flags=re.M).strip()
    if lead:
        yield "", lead
    for heading, body in zip(parts[1::2], parts[2::2], strict=True):
        yield heading.strip().strip("#").strip(), body


def _parts(text: str) -> Iterator[tuple[list[str], str]]:
    pieces = re.split(r"^###+\s+(.+)$", text, flags=re.M)
    for part in split(pieces[0]):
        yield [], part
    for heading, body in zip(pieces[1::2], pieces[2::2], strict=True):
        for part in split(body):
            yield [heading.strip()], part


def split(text: str, limit: int = PASSAGE_CHARS) -> list[str]:
    """Join paragraphs up to `limit` characters. Longer paragraphs are cut at sentences, then at words."""
    parts: list[str] = []
    current = ""
    for unit in _units(text, limit):
        if current and len(current) + len(unit) + 1 > limit:
            parts.append(current)
            current = unit
        else:
            current = f"{current}\n{unit}" if current else unit
    if current:
        parts.append(current)
    return [part for part in parts if _WORDS.search(part)]


def _units(text: str, limit: int) -> Iterator[str]:
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        if len(paragraph) <= limit:
            if paragraph:
                yield paragraph
            continue
        for sentence in re.split(r"(?<=[.!?;:])\s+|\n", paragraph):
            while len(sentence) > limit:
                cut = sentence.rfind(" ", 1, limit)
                cut = cut if cut > 0 else limit
                yield sentence[:cut]
                sentence = sentence[cut:].lstrip()
            if sentence.strip():
                yield sentence.strip()


def _id(*parts: str) -> str:
    return hashlib.sha256("\x1f".join(parts).encode()).hexdigest()[:24]

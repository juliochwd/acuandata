"""Notes on what BPS indicators mean: definition, unit, changes of method, pitfalls, and the BPS sources read.

The notes are the Markdown files in references/konsep, one `##` section per concept, so that people and agents
can also read them directly. They hold no data to cite: figures come from the WebAPI only. Two lists go with
them: tabel.csv links more national tables to notes, by title only, and sirusa.csv names the metadata pages of
BPS.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from dataclasses import dataclass
from functools import cached_property, lru_cache
from pathlib import Path

from . import ATTRIBUTION
from .errors import BpsError
from .models import Concept, DocumentResult, Item
from .text import bm25, slug, split_words

FOLDER = Path(__file__).resolve().parents[2] / "references" / "konsep"
NO_NOTE = (
    "No note on the meaning of this indicator is linked to this table. Look up its BPS name with kind "
    "concept and check that the note fits."
)
UNEXPLAINED = (
    "What this table measures has not been explained in AcuanData yet. Do not infer it from the title; use "
    "the notes of the table or a BPS publication."
)
_CHECKED = "The note was written with this table and its notes at hand."
_BY_TITLE = (
    "Matched by title only, not confirmed. Check that it fits the title, unit and notes of this table before "
    "relying on it."
)
_METADATA = "https://sirusa.web.bps.go.id/metadata/indikator/"
_FIELDS = {"Istilah lain": "aliases", "Terkait": "related", "Tabel": "tables", "Sumber": "sources"}
_CAUTION = (
    "This note is a summary made for AcuanData, not a text of BPS. "
    "Cite the BPS sources it names, after opening them."
)
_NO_FIGURES = "Figures in the note are reading examples and can be outdated. Take figures from a table."
_IN_NAME = 5  # A word in a name of the concept counts as much as five in its text.


@dataclass(frozen=True)
class Note:
    name: str
    aliases: tuple[str, ...]
    related: tuple[str, ...]
    tables: tuple[str, ...]
    sources: str
    text: str
    file: str

    @property
    def ref(self) -> str:
        return f"concept:{slug(re.sub(r' *[(].*?[)]', '', self.name))}"

    @property
    def meaning(self) -> str:
        """The paragraph with the definition, without its heading. Notes on a list or an event have none."""
        found = re.search(
            r"^[*][*]Definisi[^*]*[*][*]\s*(.+?)(?:\n\n|\Z)", self.text, re.DOTALL | re.MULTILINE
        )
        return found.group(1).strip() if found else ""

    @property
    def pitfalls(self) -> str:
        """The common mistakes, which close every note that has them."""
        return re.sub(r"^[^*]*\*\*\s*", "", self.text.partition("**Jebakan")[2]).strip()

    @cached_property
    def terms(self) -> set[str]:
        """Every name of the concept in lower case, also the short form in brackets."""
        short = re.findall(r"[(]([^)]+)[)]", self.name)
        names = [re.sub(r" *[(].*?[)]", "", self.name), *short, *self.aliases]
        return {name.casefold().strip() for name in names if len(name.strip()) > 1}

    @cached_property
    def words(self) -> Counter[str]:
        """How often each word occurs, for the ranking."""
        counted = Counter(split_words(self.text))
        for word in split_words(" ".join([self.name, *self.aliases])):
            counted[word] += _IN_NAME
        return counted


def _read(section: str, file: str) -> Note:
    name, _, rest = section.partition("\n")
    fields = dict.fromkeys(_FIELDS.values(), "")
    lines = rest.strip().split("\n")
    while lines and (match := re.match(rf"({'|'.join(_FIELDS)}): *(.*)", lines[0])):
        fields[_FIELDS[match.group(1)]] = match.group(2).strip()
        lines.pop(0)

    def items(field: str) -> tuple[str, ...]:
        return tuple(part.strip() for part in fields[field].split(";") if part.strip())

    return Note(
        name=name.strip(),
        aliases=items("aliases"),
        related=items("related"),
        tables=items("tables"),
        sources=fields["sources"],
        text="\n".join(lines).strip(),
        file=file,
    )


@lru_cache(maxsize=4)
def notes(folder: Path = FOLDER) -> tuple[Note, ...]:
    found = []
    for path in sorted(folder.glob("*.md")):
        if path.name == "README.md":  # Describes the format.
            continue
        sections = re.split(r"^## ", path.read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]
        found += [_read(section, path.name) for section in sections]
    return tuple(found)


def _list(name: str) -> list[dict[str, str]]:
    with (FOLDER / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


@lru_cache(maxsize=1)
def by_title() -> dict[str, str]:
    """National tables that no note names: the concept their title points to, or nothing if none was found."""
    return {row["ref"]: row["konsep"] for row in _list("tabel.csv")}


@lru_cache(maxsize=1)
def _metadata() -> list[dict[str, str]]:
    return _list("sirusa.csv")


def _cut(text: str, limit: int = 300) -> str:
    return (
        text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + " ... (open the note for the rest)"
    )


def _rows_about(note: Note, ref: str) -> str:
    """For a note that is only a list, such as the discontinued tables: its heading and the rows on ref."""
    rows = [line for line in note.text.splitlines() if line.startswith("|")]
    number = re.compile(rf"\b{ref.rpartition(':')[2]}\b")
    return "\n".join(rows[:1] + [row for row in rows[1:] if number.search(row)])


def for_table(ref: str) -> list[Concept]:
    """The notes on this table, the most specific first, each with how sure the link is.

    A table that is not listed gets none, also when its title looks familiar: a wrong definition is worse.
    """
    found = [(note, _CHECKED) for note in notes() if ref in note.tables]
    found.sort(key=lambda link: (link[0].tables.index(ref), len(link[0].tables)))
    likely = by_title().get(ref)
    found += [(note, _BY_TITLE) for note in notes() if note.name == likely]
    return [
        {
            "ref": note.ref,
            "name": note.name,
            "match": match,
            "meaning": note.meaning,
            "pitfalls": note.pitfalls or ("" if note.meaning else _rows_about(note, ref)),
        }
        for note, match in found[:5]
    ]


def unexplained(ref: str) -> bool:
    """Whether this is a national table that was looked at without finding what it measures."""
    return by_title().get(ref) == ""


def closest(text: str, limit: int) -> list[Note]:
    """The notes that fit a name or words best, an exact name first."""
    needle = " ".join(text.split()).casefold()
    every = notes()
    scores = bm25(set(split_words(text)), [note.words for note in every])
    ranked = [(needle in note.terms, score, note) for note, score in zip(every, scores) if score > 0]
    ranked.sort(key=lambda found: found[:2], reverse=True)
    return [note for _, _, note in ranked[:limit]]


def explained(text: str) -> bool:
    """Whether some note holds every word asked for. Otherwise the closest ones are about something else."""
    asked = set(split_words(text))
    return any(asked <= note.words.keys() for note in notes())


def find(text: str) -> list[Item]:
    """Concepts by name or words, best matches first."""
    asked = set(split_words(text))
    items: list[Item] = [
        {
            "ref": note.ref,
            "title": note.name,
            "detail": _cut(note.meaning or note.pitfalls or note.text),
            "url": None,
        }
        for note in closest(text, 8)
    ]
    pages = [row for row in _metadata() if asked and asked <= set(split_words(row["nama"]))]
    pages.sort(key=lambda row: len(row["nama"]))
    for row in pages[:5]:
        access = "definition not public" if row["akses"] == "terbatas" else "definition on this page"
        parts = ["metadata page of BPS", access, row["satuan"], row["tingkat"], row["kegiatan"]]
        items.append(
            {
                "ref": None,
                "title": row["nama"],
                "detail": " | ".join(part for part in parts if part),
                "url": _METADATA + row["id"],
            }
        )
    return items


def get(ref: str) -> DocumentResult:
    note = next((note for note in notes() if note.ref == ref), None)
    if note is None:
        raise BpsError("not_found", f"There is no note {ref}.", "Look up the concept by name.")
    known = {term: other for other in notes() for term in other.terms}
    links = [known.get(re.sub(r" *[(].*?[)]", "", name).casefold()) for name in note.related]
    addresses = re.findall(r"https?://[^\s,;)]+", note.sources)
    return {
        "title": note.name,
        "kind": "concept note",
        "summary": note.text,
        "released": None,
        "catalog_number": None,
        "publication_number": None,
        "issn": None,
        "file_size": None,
        "download_url": None,
        "related": [*note.tables, *(f"{other.ref} | {other.name}" for other in links if other)],
        "warnings": [_CAUTION, _NO_FIGURES],
        "ris": None,
        "source": {
            "ref": ref,
            "title": note.name,
            "publisher": "AcuanData, summary of BPS sources",
            "region": "Indonesia",
            "period": "see the sources",
            "unit": None,
            "survey": None,
            "page_url": addresses[0] if addresses else "https://www.bps.go.id",
            "api_urls": [],
            "last_updated": None,
            "accessed_at": max(re.findall(r"diakses (\d{4}-\d{2}-\d{2})", note.sources), default=""),
            "from_cache": True,
            "citation": note.sources or "This note only points to others. Open those for their sources.",
            "attribution": ATTRIBUTION,
        },
    }

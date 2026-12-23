#!/usr/bin/env python3
"""Find mechanical problems in a manuscript before it is submitted.

    python3 check_manuscript.py naskah.docx --profile jstar

Reads .docx, .md and .txt and changes nothing. It counts and compares; it cannot judge whether a method or a
conclusion is right. Exit code 1 means that at least one problem was found.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

_WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_REFERENCES = r"(?:daftar pustaka|references)"


@dataclass(frozen=True)
class Journal:
    """What a journal asks for. Sections are named patterns in the order of its template, references last."""

    sections: tuple[tuple[str, str], ...]
    abstract_words: tuple[int, int]
    abstract_labels: tuple[str, ...]
    keywords: tuple[int, int]
    more_words_than: int = 0
    references: int = 0
    recent_references: int = 0
    """How many references have to be at most five years older than the newest one."""
    numbered_citations: bool = False
    states_ai_use: bool = False
    in_english: bool = False


_LABELS = (
    "Introduction/Main Objectives",
    "Background Problems",
    "Novelty",
    "Research Methods",
    "Finding/Results",
)


# One entry per journal; the rules behind it are in references/journal-<name>.md.
JOURNALS = {
    "jstar": Journal(
        sections=(
            ("Abstract", r"abstract"),
            ("Pendahuluan", r"(?:1\.?\s*)?(?:pendahuluan|introduction)"),
            ("Metodologi", r"(?:2\.?\s*)?(?:metodologi|methodology|methods?)"),
            ("Hasil dan Pembahasan", r"(?:3\.?\s*)?(?:hasil dan pembahasan|results? and discussions?)"),
            ("Simpulan dan Saran", r"(?:4\.?\s*)?(?:(?:ke)?simpulan(?: dan saran)?|conclusions?.*)"),
            ("Ethics approval", r"ethics approval"),
            ("Competing interests", r"(?:competing interests?|conflicts? of interests?).*"),
            ("Daftar Pustaka", _REFERENCES),
        ),
        abstract_words=(150, 200),
        abstract_labels=_LABELS,
        keywords=(5, 10),
        more_words_than=3000,
    ),
    "asks": Journal(
        sections=(
            ("Abstract", r"abstract"),
            ("Introduction", r"(?:1\.?\s*)?introduction"),
            ("Material and Methods", r"(?:2\.?\s*)?materials? and methods?"),
            ("Results and Discussion", r"(?:3\.?\s*)?results? and discussions?"),
            ("Conclusion", r"(?:4\.?\s*)?conclusions?(?: and suggestions?)?"),
            ("Ethics approval", r"ethics approval"),
            ("Acknowledgments", r"acknowledge?ments?"),
            ("Competing interests", r"competing interests?"),
            ("Funding", r"funding"),
            ("Underlying data", r"underlying data"),
            ("Credit Authorship", r"credit authorship.*"),
            ("References", _REFERENCES),
        ),
        abstract_words=(150, 200),
        abstract_labels=_LABELS,
        keywords=(5, 10),
        references=20,
        recent_references=16,
        numbered_citations=True,
        states_ai_use=True,
        in_english=True,
    ),
}
_LEFTOVERS = (
    (r"\(MGD[^)]*\)", "template instruction"),
    (
        r"\[(?:\.\.\.|…|perlu sumber|nama|afiliasi|surel|judul|kata kunci|pernyataan|temuan|hanya)[^\]]*\]",
        "open spot",
    ),
    (r"\bDst\.", "template text"),
    (r"<!--", "comment of the outline"),
    (r"lorem ipsum", "filler text"),
)
_AI_STATEMENT = (
    r"(?:declaration|statement|disclosure)\b.{0,40}\b(?:AI|artificial intelligence)\b"
    r"|\b(?:AI|artificial intelligence)\b.{0,20}\b(?:declaration|statement|disclosure)\b"
)
# Parts of a reference with digits that are not its year: access date, address, DOI, pages.
_NO_YEARS = re.compile(
    r"accessed:?[^\d]*(?:\d{1,2}\D{1,12})?\d{4}|https?://\S+|doi:?\s*\S+|pp?\.\s*[\d–-]+", re.IGNORECASE
)
_NUMBERS = re.compile(r"\[(\d{1,3}(?:\s*[-–,]\s*\d{1,3})*)\](?:\s*[-–]\s*\[(\d{1,3})\])?")
_APPENDIX = re.compile(r"(?:daftar )?lampiran\b.*|appendi(?:x|ces)\b.*", re.IGNORECASE)
_YEAR = r"(?:19|20)\d{2}[a-z]?|t\.t\.|n\.d\."
_CITATION = re.compile(rf"\(([^()]*?\b(?:{_YEAR})[^()]*)\)")
_NARRATIVE = re.compile(
    r"\b([A-Z][\w'’-]+)(?:\s+(?:dan|and|&)\s+[A-Z][\w'’-]+|\s+(?:et al\.|dkk\.?))?"
    r"\s+\(((?:19|20)\d{2}[a-z]?)\)"
)


def read_lines(path: Path) -> list[str]:
    """Non-empty paragraphs. Table cells of a .docx count as paragraphs too."""
    if path.suffix.lower() == ".docx":
        with zipfile.ZipFile(path) as archive:
            root = ElementTree.fromstring(archive.read("word/document.xml"))  # noqa: S314 - local file
        found = ("".join(node.text or "" for node in p.iter(_WORD + "t")) for p in root.iter(_WORD + "p"))
    else:
        found = (_unmarked(line) for line in path.read_text(encoding="utf-8").splitlines())
    return [text for line in found if (text := re.sub(r"\s+", " ", line).strip())]


def _unmarked(line: str) -> str:
    if re.fullmatch(r"[\s|:-]+", line):
        return ""
    return re.sub(r"\*\*|__|^\s*#+\s*|^\s*\|", "", line).replace("|", " ")


def words(lines: list[str]) -> int:
    return len(re.findall(r"[^\W_]+(?:[-'’.,/][^\W_]+)*", " ".join(lines)))


def split_sections(lines: list[str], journal: Journal) -> dict[str, list[str]]:
    """Paragraphs by section of the journal. The part before the first heading has an empty name."""
    sections: dict[str, list[str]] = {"": []}
    current = ""
    for line in lines:
        name = next((n for n, p in journal.sections if re.fullmatch(p + r"\s*:?", line, re.IGNORECASE)), None)
        if name and name not in sections:
            current = name
            sections[current] = []
        else:
            sections[current].append(line)
    return sections


def check_journal(sections: dict[str, list[str]], journal: Journal) -> Iterator[str]:
    expected = [name for name, _ in journal.sections]
    missing = [_with_similar(name, sections) for name in expected if name not in sections]
    if missing:
        yield f"Sections not found: {', '.join(missing)}. Headings must stand alone on a line."
    order = [name for name in sections if name]
    if order != [name for name in expected if name in sections]:
        yield f"Sections are in another order than the template: {', '.join(order)}."

    body = [line for name, lines in sections.items() if name != expected[-1] for line in lines]
    if words(body) <= journal.more_words_than:
        least = journal.more_words_than
        yield f"{words(body)} words without the reference list. More than {least:,} are required."

    abstract, keywords = [], ""
    for line in sections.get("Abstract", []):
        if re.match(r"key\s?words?\b", line, re.IGNORECASE):
            keywords = re.sub(r"^key\s?words?\s*:?\s*", "", line, flags=re.IGNORECASE)
            break
        abstract.append(line)
    if abstract:
        text = " ".join(abstract)
        labels = [label for label in journal.abstract_labels if label.lower() not in text.lower()]
        if labels:
            yield f"Abstract labels not found: {', '.join(labels)}."
        count = words(abstract)
        low, high = journal.abstract_words
        if not low <= count <= high:
            yield f"The abstract has {count} words without its keywords. {low} to {high} are required."
    listed = [word.strip(" .") for word in keywords.split(";") if word.strip(" .")]
    low, high = journal.keywords
    if "Abstract" in sections and not low <= len(listed) <= high:
        yield f"{len(listed)} keywords separated by semicolons found. The template asks for {low} to {high}."
    if listed != sorted(listed, key=str.casefold):
        yield "Keywords are not in alphabetical order."

    text = "\n".join(line for part in sections.values() for line in part)
    if journal.states_ai_use and not re.search(_AI_STATEMENT, text, re.IGNORECASE | re.MULTILINE):
        yield "No statement on the use of AI found. This journal requires one if AI was used."
    if journal.in_english:
        left = re.findall(r"^(?:Tabel|Gambar|Sumber)\b.{0,40}", text, re.MULTILINE)
        if left:
            yield f"{len(left)} x Indonesian caption in an English manuscript, first: {left[0]}"
    entries = sections.get(expected[-1], [])
    if len(entries) < journal.references:
        yield f"{len(entries)} references found. At least {journal.references} are required."
    dated = [re.findall(r"\b(?:19|20)\d{2}\b", re.sub(_NO_YEARS, " ", entry)) for entry in entries]
    years = [int(found[-1]) for found in dated if found]
    recent = sum(year >= max(years) - 5 for year in years) if years else 0
    if entries and recent < journal.recent_references:
        yield (
            f"About {recent} references are from the last five years. "
            f"{journal.recent_references} primary sources that recent are required."
        )


def _with_similar(name: str, sections: dict[str, list[str]]) -> str:
    """The name of a missing section, with the short line of the text that probably is its heading."""
    stems = [word[:5].casefold() for word in re.findall(r"[A-Za-z]{5,}", name)]
    for lines in sections.values():
        for line in lines:
            if len(line.split()) <= 6 and any(stem in line.casefold() for stem in stems):
                return f"{name} (the text has '{line}')"
    return name


def check_text(lines: list[str]) -> Iterator[str]:
    text = "\n".join(lines)
    for pattern, what in _LEFTOVERS:
        found = re.findall(pattern, text, re.IGNORECASE if what != "template text" else 0)
        if found:
            yield f"{len(found)} x {what} left in the text, first: {found[0]}"
    if "webapi.bps.go.id/v1" in text:
        yield "A WebAPI address is in the text. Cite the public page of the table instead."
    if re.search(r"(?:download|cover)\.php\?f=", text):
        yield "A temporary BPS download link is in the text. Cite the public page instead."
    if re.search(r"doi\.org/https?://", text):
        yield "A DOI link has a doubled prefix (doi.org/https://)."
    if re.search(r"(?<![\d.,])0[.,]000(?!\d)", text):
        yield "A p-value is written as 0.000. Write < 0.001 (Indonesian: < 0,001)."
    comma, dot = (len(re.findall(rf"(?<![\d.,])\d+\{mark}\d{{1,2}}(?![\d.,])", text)) for mark in ",.")
    if comma >= 5 and dot >= 5:
        yield f"Decimals are written both ways: {comma} with a comma, {dot} with a dot (or section numbers)."
    for kind in ("Tabel", "Gambar", "Table", "Figure"):
        # "Tabel 3." in an article, "Tabel 4.1" in a thesis: there the numbers start again in each chapter.
        numbers: dict[str, set[int]] = {}
        for chapter, number in re.findall(rf"^{kind}\s+(?:(\d+)\.)?(\d+)(?=\s|[.:]|$)", text, re.MULTILINE):
            numbers.setdefault(chapter, set()).add(int(number))
        for chapter, used in sorted(numbers.items()):
            prefix = f"{chapter}." if chapter else ""
            for number in sorted(used):
                if len(re.findall(rf"\b{kind}\s+{re.escape(prefix)}{number}(?!\.?\d)", text)) < 2:
                    yield f"{kind} {prefix}{number} is not mentioned in the text."
            if used != set(range(1, max(used) + 1)):
                listed = ", ".join(f"{prefix}{number}" for number in sorted(used))
                yield f"{kind} numbers have a gap: {listed}."


def check_references(lines: list[str]) -> Iterator[str]:
    """Match citations and reference list by first author and year, in both directions."""
    heading = re.compile(_REFERENCES, re.IGNORECASE)
    start = next((number for number, line in enumerate(lines) if heading.fullmatch(line)), None)
    if start is None:
        return
    cited = set(_citations(" ".join(lines[:start])))
    end = _end_of_references(lines, start)
    listed = [
        (entry, re.sub(r"^\[?\d*[\].]?\s*", "", entry), match.group(1))
        for entry in lines[start + 1 : end]
        if (match := re.search(rf"\(({_YEAR})", entry))
    ]
    for name, year in sorted(cited):
        if not any(year == other and _same_author(name, author) for _, author, other in listed):
            yield f"Cited but not in the reference list: {name} ({year})"
    for entry, author, year in listed:
        if not any(year == other and _same_author(name, author) for name, other in cited):
            yield f"In the reference list but not cited: {entry[:90]}"


def _end_of_references(lines: list[str], start: int) -> int:
    """The line of the first appendix after the reference list, or the end of the text."""
    return next((n for n in range(start + 1, len(lines)) if _APPENDIX.fullmatch(lines[n])), len(lines))


def _uses_numbers(lines: list[str]) -> bool:
    text = " ".join(lines)
    return len(_NUMBERS.findall(text)) > 2 * len(list(_citations(text)))


def check_numbers(lines: list[str]) -> Iterator[str]:
    """Match numbered citations and the reference list, in both directions and in order."""
    heading = re.compile(_REFERENCES, re.IGNORECASE)
    start = next((number for number, line in enumerate(lines) if heading.fullmatch(line)), None)
    if start is None:
        return
    listed = {
        # Word can number the list by itself. Then the text holds no numbers and the position counts.
        int(match.group(1)) if (match := re.match(r"\[(\d{1,3})\]", entry)) else position: entry
        for position, entry in enumerate(lines[start + 1 : _end_of_references(lines, start)], 1)
    }
    cited: list[int] = []
    for match in _NUMBERS.finditer(" ".join(lines[:start])):
        for part in match.group(1).split(","):
            ends = [int(number) for number in re.findall(r"\d+", part)]
            cited += range(ends[0], ends[-1] + 1)
        if match.group(2) and cited:
            cited += range(cited[-1] + 1, int(match.group(2)) + 1)
    order = list(dict.fromkeys(cited))
    for number in sorted(set(order) - set(listed)):
        yield f"Cited but not in the reference list: [{number}]"
    for number in sorted(set(listed) - set(order)):
        yield f"In the reference list but not cited: {listed[number][:90]}"
    if order != sorted(order):
        early = next(later for first, later in zip(order, order[1:]) if later < first)
        yield f"References are not numbered in the order of the text: [{early}] comes after a higher number."


def _citations(text: str) -> Iterator[tuple[str, str]]:
    for group in _CITATION.findall(text):
        for part in group.split(";"):
            match = re.search(rf"^(.*?),?\s*({_YEAR})", part.strip())
            if not match:
                continue
            name = re.sub(
                r"^(?:lihat|dalam|see|e\.g\.,?|misalnya)\s+", "", match.group(1), flags=re.IGNORECASE
            )
            name = re.split(r"\s+(?:et al|dkk|dan|and|&)\b|,|\[", name)[0].strip()
            if re.match(r"[A-Z]", name) and not re.search(r"\d", name) and not _MONTH.match(name):
                yield name, match.group(2)
    yield from _NARRATIVE.findall(text)


_MONTH = re.compile(
    r"(?:Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember|Tahun|Triwulan|"
    r"Semester|Periode)\b"
)


def _same_author(cited: str, listed: str) -> bool:
    plain = listed.casefold()
    name = cited.casefold()
    if name.startswith("bps"):
        return plain.startswith(("badan pusat statistik", "bps"))
    return plain.startswith(name) or name.split()[-1] == re.split(r"[,\s]", plain)[0]


def check(path: Path, profile: str) -> dict[str, object]:
    lines = read_lines(path)
    journal = JOURNALS.get(profile)
    sections = split_sections(lines, journal or JOURNALS["jstar"])
    numbered = journal.numbered_citations if journal else _uses_numbers(lines)
    problems = [
        *(check_journal(sections, journal) if journal else ()),
        *check_text(lines),
        *(check_numbers(lines) if numbered else check_references(lines)),
    ]
    return {
        "file": path.name,
        "profile": profile,
        "words": {name or "before the abstract": words(text) for name, text in sections.items()},
        "problems": problems,
        "not_checked": "Method, reasoning, truth of the figures, support by the cited sources, layout.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("file", type=Path)
    parser.add_argument("--profile", choices=("general", *JOURNALS), default="general")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = check(args.file, args.profile)
    except (OSError, KeyError, UnicodeDecodeError, zipfile.BadZipFile, ElementTree.ParseError) as error:
        print(f"Cannot read {args.file}: {error}. Use a .docx, .md or .txt file.", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())

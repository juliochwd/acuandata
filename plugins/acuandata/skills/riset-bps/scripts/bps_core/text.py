"""Turning BPS text, HTML tables and Indonesian number spelling into plain values."""

from __future__ import annotations

import html
import math
import re
from collections.abc import Mapping, Sequence
from html.parser import HTMLParser

_BREAKS = {"p", "br", "li", "div", "tr", "ul", "ol", "h1", "h2", "h3", "h4"}
_SKIP = {"style", "script", "head", "title"}
_ID_NUMBER = re.compile(r"-?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?")


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _BREAKS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in _BREAKS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def lines(value: object) -> list[str]:
    """Plain, non-empty lines of a text that may hold HTML, escaped once or twice."""
    if not value:
        return []
    raw = str(value)
    for _ in range(2):
        if "&lt;" in raw or "&amp;" in raw:
            raw = html.unescape(raw)
    parser = _Text()
    parser.feed(raw)
    parser.close()
    found = (re.sub(r"\s+", " ", part).strip() for part in "".join(parser.parts).split("\n"))
    return [line for line in found if line and line != "-"]


def unspaced(text: str) -> str:
    """`B A T A M` as `BATAM`. BPS writes a few names letter by letter."""
    return re.sub(r"\b(?:\w ){2,}\w\b", lambda match: match.group().replace(" ", ""), text)


def starts_word(part: str, text: str) -> bool:
    """Whether `part` stands at the start of a word, so that `nad` is not found in `manado`."""
    return re.search(rf"(?<!\w){re.escape(part)}", text) is not None


def has_words(part: str, text: str) -> bool:
    """Whether `part` stands in the text as whole words, so that `niger` is not found in `nigeria`."""
    return re.search(rf"(?<!\w){re.escape(part)}(?!\w)", text) is not None if part else False


def plain(value: object) -> str:
    return " ".join(lines(value))


def paragraphs(value: object) -> str:
    """Like `plain`, for texts where BPS wraps lines in the middle of a sentence."""
    return re.sub(r"\s+", " ", " ".join(lines(value)))


def label(value: object, language: str = "id") -> str:
    """A bilingual SIMDASI label such as `Maret/<i>March</i>`, reduced to one language."""
    raw = html.unescape(str(value or ""))
    english = " ".join(plain(match) for match in re.findall(r"<i>(.*?)</i>", raw, flags=re.S | re.I)).strip()
    if language == "en" and english:
        return english
    indonesian = plain(re.sub(r"<i>.*?</i>", " ", raw, flags=re.S | re.I)).strip()
    return re.sub(r"\s*/$", "", indonesian) or english


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:120] or "tabel"


def indonesian_number(value: str, decimals: int | None = None) -> int | float | None:
    """Read `1.088,78` as 1088.78. Return None when the spelling is not certain.

    `decimals` is what BPS declares for the column. It settles the one ambiguous case, a single dot
    followed by three digits in a column that has three decimals.
    """
    text = value.strip().replace("\u2212", "-").replace("\xa0", "")
    if not _ID_NUMBER.fullmatch(text):
        return None
    if decimals == 3 and re.fullmatch(r"-?\d{1,3}\.\d{3}", text):
        return None
    number = text.replace(".", "")
    return float(number.replace(",", ".")) if "," in number else int(number)


class _Grid(HTMLParser):
    """Collects table cells and expands colspan and rowspan, so every column stays aligned."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        # Merged cells by column, with the rows they still cover. Cells opened in the current row wait in
        # `_opened`, so that they do not count for this row.
        self._pending: dict[int, tuple[int, str]] = {}
        self._opened: dict[int, tuple[int, str]] = {}
        self._row: dict[int, str] | None = None
        self._cell: list[str] | None = None
        self._span = (1, 1)
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIP:
            self._skip += 1
        elif tag == "tr":
            self._end_row()
            self._row = {}
        elif tag in {"td", "th"}:
            self._end_cell()
            if self._row is None:
                self._row = {}
            values = dict(attrs)
            self._span = (_span(values.get("colspan")), _span(values.get("rowspan")))
            self._cell = []
        elif tag == "br" and self._cell is not None:
            self._cell.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP:
            self._skip = max(0, self._skip - 1)
        elif tag in {"td", "th"}:
            self._end_cell()
        elif tag in {"tr", "table"}:
            self._end_row()

    def handle_data(self, data: str) -> None:
        if self._cell is not None and not self._skip:
            self._cell.append(data)

    def finish(self) -> None:
        """Keep the last row of a table whose closing tag is missing."""
        self._end_row()

    def _end_cell(self) -> None:
        if self._cell is None or self._row is None:
            return
        text = re.sub(r"\s+", " ", "".join(self._cell)).strip()
        self._cell = None
        column = 0
        for _ in range(self._span[0]):
            while column in self._row or column in self._pending:
                column += 1
            self._row[column] = text
            if self._span[1] > 1:
                self._opened[column] = (self._span[1] - 1, text)
            column += 1

    def _end_row(self) -> None:
        self._end_cell()
        if self._row is None:
            return
        for column, (left, text) in list(self._pending.items()):
            self._row[column] = text
            if left > 1:
                self._pending[column] = (left - 1, text)
            else:
                del self._pending[column]
        self._pending.update(self._opened)
        self._opened.clear()
        width = max(self._row, default=-1) + 1
        self.rows.append([self._row.get(column, "") for column in range(width)])
        self._row = None


def _span(value: str | None) -> int:
    return min(max(int(value), 1), 200) if value and value.isdigit() else 1


def table_grid(markup: str) -> list[list[str]]:
    """Rows of an HTML table with merged cells repeated, empty rows and columns removed."""
    parser = _Grid()
    parser.feed(markup)
    parser.close()
    parser.finish()
    width = max((len(row) for row in parser.rows), default=0)
    padded = [row + [""] * (width - len(row)) for row in parser.rows]
    kept = [row for row in padded if any(row)]
    used = [column for column in range(width) if any(row[column] for row in kept)]
    return [[row[column] for column in used] for row in kept]


def split_words(text: str) -> list[str]:
    return re.findall(r"\w+", text.casefold())


def bm25(asked: set[str], documents: Sequence[Mapping[str, int]]) -> list[float]:
    """How well each document, given as counted words, fits the words asked for.

    BM25 is the usual measure for full-text search; 1.2 and 0.75 are its usual constants.
    """
    lengths = [sum(document.values()) for document in documents]
    average = sum(lengths) / max(len(lengths), 1) or 1
    weights = {}
    for word in sorted(asked):
        having = sum(word in document for document in documents)
        weights[word] = math.log(1 + (len(documents) - having + 0.5) / (having + 0.5))
    return [
        sum(
            weight * document[word] * 2.2 / (document[word] + 1.2 * (0.25 + 0.75 * length / average))
            for word, weight in weights.items()
            if word in document
        )
        for document, length in zip(documents, lengths)
    ]

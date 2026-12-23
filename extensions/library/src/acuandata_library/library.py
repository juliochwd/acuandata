"""The library: knowledge files and publications, kept searchable while they change.

Keyword search always works. The LightRAG index joins in with a small model on the computer of the user, so no
text leaves it. Who chooses Nemotron at OpenRouter gets that first, and the small model when it fails.
Every result says which way was used and what was missing.
"""

from __future__ import annotations

import contextlib
import logging
import os
import re
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path
from typing import Protocol

import numpy as np
from typing_extensions import TypedDict  # Before Python 3.12, Pydantic needs this one for the schemas.

from . import corpus as texts
from . import embedding, openrouter
from .corpus import Concept, Corpus, Passage
from .embedding import Embedder
from .errors import LibraryError
from .index import Index
from .lexical import BM25
from .vectors import Store, checksum

MODELS_VARIABLE = "ACUANDATA_LIBRARY_MODELS"
WAIT_SECONDS = 20.0
LIMIT = 4  # Notes, and as many pages of publications.
_POOL = 30
_RRF = 60
_LONGEST_NAME = 10  # Words
_IN_NAME = 5  # A word in a name of the concept counts as much as five in its text.
_log = logging.getLogger(__name__)


class PassageResult(TypedDict):
    text: str
    document: str
    section: str
    page: int | None
    sources: list[str]
    ref: str | None


class ConceptResult(TypedDict):
    name: str
    also_called: list[str]
    related: list[str]
    tables: list[str]


class SearchResult(TypedDict):
    passages: list[PassageResult]
    concepts: list[ConceptResult]
    method: str
    warnings: list[str]


class IndexStatus(TypedDict):
    model: str
    ready: bool
    problem: str | None


class Status(TypedDict):
    knowledge_files: int
    concepts: int
    publications: list[str]
    passages: int
    indexes: list[IndexStatus]


class Reranker(Protocol):
    def rerank(self, query: str, passages: Sequence[str]) -> list[float]: ...


@dataclass(frozen=True)
class Models:
    """The models in order of preference. Each has a label, a name for its files, and a way to open it."""

    embedders: Sequence[tuple[str, str, Callable[[], Embedder]]]
    reranker: Reranker | None = None


@dataclass(frozen=True)
class _Loaded:
    signature: tuple[tuple[str, int, int], ...]
    corpus: Corpus
    by_id: dict[str, Passage]
    names: dict[str, list[str]]
    concepts: BM25
    notes: tuple[list[str], BM25]
    pages: tuple[list[str], BM25]

    def by_words(self, query: str, keywords: Sequence[str]) -> list[list[str]]:
        """Lists of passage ids, best first: concepts by name and by content, notes, and publications."""
        text = " ".join([query, *keywords])
        exact = [key for term in (*keywords, query) for key in self._named_in(term)]
        concepts = self.corpus.concepts
        return [
            list(dict.fromkeys(exact)),
            [concepts[index].passages[0] for index in self.concepts.search(text, _POOL)],
            *([ids[index] for index in words.search(text, _POOL)] for ids, words in (self.notes, self.pages)),
        ]

    def merged(self, rankings: Sequence[Sequence[str]]) -> list[Passage]:
        """One list, in which the best note and the best page of a publication take turns.

        Notes are found in more ways than pages, so in a common ranking they would hide the publications.
        """
        pages = set(self.pages[0])
        notes = merge([[key for key in ranking if key not in pages] for ranking in rankings])
        found = merge([[key for key in ranking if key in pages] for ranking in rankings])
        turns = [key for pair in zip_longest(notes, found) for key in pair if key]
        return [self.by_id[key] for key in turns]

    def _named_in(self, text: str) -> list[str]:
        """Lead passages of the concepts whose name occurs in the text, longer names first."""
        found: list[tuple[int, str]] = []
        rest = f" {_name(text)} "
        for length in range(min(len(rest.split()), _LONGEST_NAME), 0, -1):
            words = rest.split()
            for start in range(len(words) - length + 1):
                name = " ".join(words[start : start + length])
                if name in self.names and f" {name} " in rest:
                    found += [(length, key) for key in self.names[name]]
                    # A name inside a longer one, such as inflasi in inflasi inti, means the longer one.
                    rest = rest.replace(f" {name} ", " | ")
        return [key for _, key in found]


def _names(corpus: Corpus) -> dict[str, list[str]]:
    """Lead passages by the name of the concept, with and without brackets, abbreviation and other names."""
    found: dict[str, list[str]] = {}
    for concept in corpus.concepts:
        short = re.sub(r"\s*\([^)]*\)", "", concept.name)
        for name in {concept.name, short, *re.findall(r"\(([^)]*)\)", concept.name), *concept.aliases}:
            found.setdefault(_name(name), []).append(concept.passages[0])
    return found


def _described(concept: Concept, passages: dict[str, Passage]) -> str:
    names = " ".join([concept.name, *concept.aliases])
    return " ".join([names] * _IN_NAME + [passages[key].text for key in concept.passages])


def _name(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


def default_models(cache: Path) -> Models:
    """The model on this computer. Nemotron goes before it only when the user chose it.

    A key alone is not a choice: many people have one in their environment for something else, and the free
    models may keep what they are sent.
    """

    def local() -> Embedder:
        folder = cache / "model"
        if not embedding.installed(folder):
            embedding.install(folder)
        return embedding.E5Embedder(folder)

    on_this_computer = ("the model on this computer", "local", local)
    choice = os.environ.get(MODELS_VARIABLE, "").strip().lower()
    if choice in {"", "local"} or choice.startswith("${"):
        return Models([on_this_computer])
    if choice != "nemotron":
        raise LibraryError(f"{MODELS_VARIABLE} has an unknown value.", "Use local or nemotron.")
    key = openrouter.load_key()
    if not key:
        raise LibraryError(
            f"{MODELS_VARIABLE} asks for Nemotron, but there is no OpenRouter key.",
            "Store one with acuandata-library key, or remove the setting to use the model on this computer.",
        )
    service = openrouter.OpenRouter(key)
    nemotron = ("Nemotron at OpenRouter", "nemotron", lambda: openrouter.NemotronEmbedder(service))
    return Models([nemotron, on_this_computer], service)


class Library:
    def __init__(
        self, knowledge: Sequence[Path], data: Path, cache: Path, models: Models | None = None
    ) -> None:
        self._knowledge = [folder for folder in knowledge if folder.is_dir()]
        self._publications = data / "publications"
        self._cache = cache
        models = models or default_models(cache)
        self._reranker = models.reranker
        self._indexes = [
            Index(label, cache / "index" / name, cache / f"{name}.sqlite", open_embedder)
            for label, name, open_embedder in models.embedders
        ]
        self._scores: Store | None = None
        self._loaded: _Loaded | None = None
        self._lock = threading.Lock()

    @property
    def publications(self) -> Path:
        return self._publications

    # -- search -------------------------------------------------------------------------------------

    def search(
        self, query: str, keywords: Sequence[str] = (), *, limit: int = LIMIT, wait: float = WAIT_SECONDS
    ) -> SearchResult:
        """The best notes and the best pages of publications, up to the limit for each of the two."""
        loaded = self._load()
        if not loaded.corpus.passages:
            raise LibraryError("The library is empty.", "Add a publication, or set ACUANDATA_KNOWLEDGE.")
        words = [word.strip() for word in keywords if word.strip()]
        rankings = loaded.by_words(query, words)
        method = "keywords"
        warnings: list[str] = []
        deadline = time.monotonic() + wait
        for position, index in enumerate(self._indexes):
            others = self._indexes[position + 1 :]
            # There is no need to wait for this model when another one can answer at once.
            ready = any(other.ready(loaded.corpus) for other in others)
            patience = 0 if ready else (deadline - time.monotonic()) / (1 + len(others))
            try:
                lists = index.get(loaded.corpus, max(patience, 0)).search(query, words)
            except LibraryError as error:
                warnings.append(str(error))
            except (
                Exception
            ) as error:  # LightRAG has no documented exceptions, and the other ways still work.
                _log.exception("the search with %s failed", index.label)
                warnings.append(f"The search with {index.label} failed ({type(error).__name__}).")
            else:
                rankings += [[key for key in ranking if key in loaded.by_id] for ranking in lists]
                method = f"keywords and LightRAG with {index.label}"
                break
        else:
            warnings.append("Only keyword search was used, so passages in other words may be missing.")
        candidates = loaded.merged(rankings)[:_POOL]
        if self._reranker and len(candidates) > 1:
            try:
                candidates = self._sorted(self._reranker, query, candidates)
                method += ", sorted by the reranker"
            except LibraryError as error:
                if str(error) not in warnings:
                    warnings.append(str(error))
        left = {True: limit, False: limit}
        chosen = []
        for passage in candidates:
            kind = passage.page is None
            if left[kind]:
                left[kind] -= 1
                chosen.append(passage)
        if not chosen:
            warnings.append("Nothing found. Try other words, also the terms BPS uses.")
        if any(not passage.sources for passage in chosen):
            warnings.append("Passages without sources are guidance written for AcuanData. Do not cite them.")
        return {
            "passages": [_shown(passage) for passage in chosen],
            "concepts": _concepts(loaded, chosen),
            "method": method,
            "warnings": warnings,
        }

    def _sorted(self, reranker: Reranker, query: str, passages: list[Passage]) -> list[Passage]:
        """The passages by the score of the reranker. The scores of a repeated question are remembered."""
        if self._scores is None:
            self._scores = Store(self._cache / "scores.sqlite")
        key = checksum(openrouter.RERANK_MODEL, query, *(passage.id for passage in passages))
        stored = self._scores.get([key]).get(key, b"")
        if len(stored) == 8 * len(passages):
            scores = np.frombuffer(stored, dtype="<f8").tolist()
        else:
            scores = reranker.rerank(query, [passage.indexed for passage in passages])
            self._scores.put({key: np.array(scores, dtype="<f8").tobytes()})
        order = sorted(range(len(passages)), key=lambda position: -scores[position])
        return [passages[position] for position in order]

    # -- files --------------------------------------------------------------------------------------

    def _signature(self) -> tuple[tuple[str, int, int], ...]:
        files = [file for folder in self._knowledge for file in texts.knowledge_files(folder)]
        files += self._publications.glob("*.json")
        entries = []
        for file in sorted(files):
            with contextlib.suppress(FileNotFoundError):
                stat = file.stat()
                entries.append((str(file), stat.st_mtime_ns, stat.st_size))
        return tuple(entries)

    def _load(self) -> _Loaded:
        """The current content of the files. It is only read again when a file changed."""
        with self._lock:
            signature = self._signature()
            if self._loaded is None or self._loaded.signature != signature:
                corpus = texts.read_knowledge(self._knowledge)
                corpus.passages += texts.read_publications(self._publications)
                unique = {passage.id: passage for passage in corpus.passages}
                corpus.passages = list(unique.values())
                aliases = {(c.document, c.name): " ".join(c.aliases) for c in corpus.concepts}

                def by_words(passages: list[Passage]) -> tuple[list[str], BM25]:
                    found = [
                        f"{p.indexed} {aliases.get((p.document, p.concept or ''), '')}" for p in passages
                    ]
                    return [p.id for p in passages], BM25(found)

                self._loaded = _Loaded(
                    signature,
                    corpus,
                    unique,
                    _names(corpus),
                    BM25([_described(concept, unique) for concept in corpus.concepts]),
                    by_words([p for p in corpus.passages if p.page is None]),
                    by_words([p for p in corpus.passages if p.page is not None]),
                )
            return self._loaded

    # -- upkeep -------------------------------------------------------------------------------------

    def prepare(self, report: Callable[[str], None] = lambda _: None) -> None:
        """Make every index now and wait for it, also the ones that are only needed when another fails."""
        loaded = self._load()
        problems = []
        for index in self._indexes if loaded.corpus.passages else []:
            index.retry()
            try:
                index.get(loaded.corpus, wait=3600)
                report(f"Ready: {index.label}.")
            except LibraryError as error:
                problems.append(error)
                report(f"Not ready: {index.label}. {error}")
        if problems and len(problems) == len(self._indexes):
            raise problems[-1]

    def status(self) -> Status:
        loaded = self._load()
        return {
            "knowledge_files": sum(file.endswith(".md") for file, _, _ in loaded.signature),
            "concepts": len(loaded.corpus.concepts),
            "publications": sorted({p.document for p in loaded.corpus.passages if p.page is not None}),
            "passages": len(loaded.by_id),
            "indexes": [
                {"model": index.label, "ready": index.ready(loaded.corpus), "problem": index.problem()}
                for index in self._indexes
            ],
        }

    def close(self) -> None:
        for index in self._indexes:
            index.close()


def merge(rankings: Sequence[Sequence[str]]) -> list[str]:
    """Reciprocal rank fusion: a passage that ranks high in several lists comes first."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for position, key in enumerate(ranking):
            scores[key] = scores.get(key, 0.0) + 1 / (_RRF + position + 1)
    return sorted(scores, key=lambda key: -scores[key])


def _concepts(loaded: _Loaded, passages: list[Passage]) -> list[ConceptResult]:
    wanted = dict.fromkeys((passage.document, passage.concept) for passage in passages if passage.concept)
    known = {(concept.document, concept.name): concept for concept in loaded.corpus.concepts}
    found = [known[key] for key in wanted if key in known]
    return [
        ConceptResult(
            name=concept.name,
            also_called=concept.aliases,
            related=concept.related,
            tables=concept.tables,
        )
        for concept in found
        if concept.aliases or concept.related or concept.tables
    ][:5]


def _shown(passage: Passage) -> PassageResult:
    return {
        "text": passage.text,
        "document": passage.document,
        "section": passage.heading,
        "page": passage.page,
        "sources": list(passage.sources),
        "ref": passage.ref,
    }

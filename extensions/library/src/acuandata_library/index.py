"""One LightRAG index per embedding model, prepared in the background and replaced when the files change.

Vectors of different models cannot be compared, so each model has its own index. An index lives in a folder
named after its exact content, so an index that does not fit the files can never be used by mistake.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import shutil
import tempfile
import threading
import time
import uuid
from collections.abc import Callable
from concurrent.futures import Future
from concurrent.futures import TimeoutError as NotFinished
from importlib.metadata import version
from pathlib import Path

from .corpus import Corpus
from .embedding import Embedder
from .errors import LibraryError, ServiceError
from .graph import Graph
from .vectors import Store, StoredEmbedder

FORMAT = 1  # Raise when passages, graph or index change in a way that old indexes do not fit.
_DONE = "complete.json"
_RETRY_SECONDS = 60.0
_KEEP_SECONDS = 86_400.0
_CLOSE_SECONDS = 2.0
_log = logging.getLogger(__name__)


class Index:
    def __init__(self, label: str, folder: Path, store: Path, open_embedder: Callable[[], Embedder]) -> None:
        self.label = label
        self._folder = folder
        self._store = store
        self._open_embedder = open_embedder
        self._embedder: StoredEmbedder | None = None
        self._lock = threading.Lock()
        self._working = threading.Lock()
        self._closed = False
        self._open: tuple[str, Graph] | None = None
        self._pending: tuple[str, Future[Graph]] | None = None
        self._failed: tuple[str, float, LibraryError] | None = None

    def get(self, corpus: Corpus, wait: float) -> Graph:
        """The index for this corpus. When `wait` seconds are not enough, the work goes on without us."""
        key = fingerprint(corpus)
        with self._lock:
            if self._open and self._open[0] == key:
                return self._open[1]
            if self._failed and self._failed[0] == key and time.time() < self._failed[1]:
                raise self._failed[2]
            if self._pending is None or self._pending[0] != key:
                self._pending = (key, self._start(key, corpus))
            pending = self._pending[1]
        try:
            return pending.result(timeout=wait)
        except NotFinished:
            raise LibraryError(
                f"The index of {self.label} is still being prepared in the background.",
                "Ask again in a minute for more complete results.",
            ) from None

    def retry(self) -> None:
        """Forget an earlier failure, for a person who asks for a new attempt."""
        with self._lock:
            self._failed = None

    def ready(self, corpus: Corpus) -> bool:
        return (self._folder / fingerprint(corpus) / _DONE).is_file()

    def problem(self) -> str | None:
        with self._lock:
            return str(self._failed[2]) if self._failed else None

    def close(self) -> None:
        """Stop without waiting long for a silent service. Finished vectors are already stored."""
        self._closed = True
        with self._lock:
            pending = self._pending
        if pending:
            with contextlib.suppress(LibraryError, NotFinished):
                pending[1].result(timeout=_CLOSE_SECONDS)
        with self._lock:
            if self._open:
                self._open[1].close()
                self._open = None

    # -- in the background --------------------------------------------------------------------------

    def _start(self, key: str, corpus: Corpus) -> Future[Graph]:
        """Prepare in a thread that ends with the application. Python would wait for those of an executor."""
        future: Future[Graph] = Future()

        def work() -> None:
            with self._working:
                try:
                    if self._closed:
                        raise LibraryError("The library was closed.", "Open it again.")
                    future.set_result(self._prepare(key, corpus))
                except BaseException as error:
                    future.set_exception(error)

        threading.Thread(target=work, name="library-index", daemon=True).start()
        return future

    def _prepare(self, key: str, corpus: Corpus) -> Graph:
        try:
            if self._embedder is None:
                self._embedder = StoredEmbedder(self._open_embedder(), Store(self._store))
            graph = self._load(key, corpus, self._embedder)
        except Exception as error:
            problem = _library_error(error)
            if problem is None:
                _log.exception("the index of %s could not be prepared", self.label)
                problem = LibraryError(
                    f"The index of {self.label} could not be prepared ({type(error).__name__}).",
                    "Run acuandata-library setup to see the details.",
                )
            until = problem.until if isinstance(problem, ServiceError) else time.time() + _RETRY_SECONDS
            with self._lock:
                self._failed = (key, until, problem)
                self._pending = None
            raise problem from None
        with self._lock:
            old, self._open = self._open, (key, graph)
            self._pending = self._failed = None
        if old:
            old[1].close()
        return graph

    def _load(self, key: str, corpus: Corpus, embedder: StoredEmbedder) -> Graph:
        folder = self._folder / key
        if (folder / _DONE).is_file():
            try:
                return _opened(folder, embedder)
            except Exception:  # LightRAG has no documented exceptions. A damaged index is made again.
                _log.exception("the stored index of %s cannot be opened", self.label)
                shutil.rmtree(folder, ignore_errors=True)
        embedder.passages(Graph.texts(corpus))
        self._folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        building = Path(tempfile.mkdtemp(prefix="building-", dir=self._folder))
        try:
            workspace = f"w{uuid.uuid4().hex[:12]}"  # New for every attempt, see Graph.
            graph = Graph(building, embedder, workspace)
            try:
                graph.fill(corpus)
            finally:
                graph.close()
            (building / _DONE).write_text(json.dumps({"workspace": workspace}))
            # Another process may have finished the same index first. Then that one is used.
            with contextlib.suppress(OSError):
                building.rename(folder)
        finally:
            shutil.rmtree(building, ignore_errors=True)
        self._remove_old(keep=folder)
        return _opened(folder, embedder)

    def _remove_old(self, keep: Path) -> None:
        """Leave the newest other index, and anything another process may have used in the last day."""
        others = []
        for folder in self._folder.iterdir():
            with contextlib.suppress(OSError):
                if folder != keep:
                    others.append((folder.stat().st_mtime, folder))
        for changed, folder in sorted(others, reverse=True)[1:]:
            if time.time() - changed > _KEEP_SECONDS:
                shutil.rmtree(folder, ignore_errors=True)


def _library_error(error: BaseException | None) -> LibraryError | None:
    """LightRAG wraps the failures of an embedder in its own."""
    while error:
        if isinstance(error, LibraryError):
            return error
        error = error.__cause__
    return None


def _opened(folder: Path, embedder: StoredEmbedder) -> Graph:
    """Open a copy of the index, because LightRAG lets only one application at a time use a folder."""
    workspace = json.loads((folder / _DONE).read_text())["workspace"]
    own = Path(tempfile.mkdtemp(prefix="acuandata-library-"))
    try:
        shutil.copytree(folder, own, dirs_exist_ok=True)
        return Graph(own, embedder, workspace, temporary=True)
    except BaseException:
        shutil.rmtree(own, ignore_errors=True)
        raise


def fingerprint(corpus: Corpus) -> str:
    digest = hashlib.sha256(f"{FORMAT}|{version('lightrag-hku')}".encode())
    for passage in corpus.passages:
        digest.update(passage.id.encode())
    for concept in corpus.concepts:
        fields = [
            concept.name,
            concept.summary,
            *concept.aliases,
            "|",
            *concept.related,
            "|",
            *concept.passages[:1],
        ]
        digest.update("\x1f".join(fields).encode())
    return digest.hexdigest()[:32]

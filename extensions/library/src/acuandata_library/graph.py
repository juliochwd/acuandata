"""The LightRAG index: built from the corpus and searched without any language model.

LightRAG normally asks a language model to find entities and relations in every piece of text, and again to
answer a question. Neither is needed here. The knowledge files already name their concepts and relations, so
the graph is handed over ready-made, and the AI application of the user writes the answer.
"""

from __future__ import annotations

import asyncio
import contextlib
import functools
import logging
import os
import shutil
import sys
import threading
from collections.abc import Awaitable, Callable, Coroutine
from pathlib import Path
from typing import Any, TypeVar

import numpy as np
from numpy.typing import NDArray

from .corpus import Corpus, Passage
from .embedding import Embedder

T = TypeVar("T")
_CANDIDATES = 30


class _Characters:
    """LightRAG measures its limits in tokens. Counting characters instead works the same for every model."""

    def encode(self, text: str) -> list[int]:
        return [ord(character) for character in text]

    def decode(self, tokens: list[int]) -> str:
        return "".join(map(chr, tokens))


async def _no_language_model(*_: Any, **__: Any) -> str:
    raise RuntimeError("AcuanData does not give LightRAG a language model.")


class _Loop:
    """LightRAG shares its locks within a process, and they belong to one event loop. So there is only one."""

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, name="lightrag", daemon=True)
        self._thread.start()

    def run(self, work: Coroutine[Any, Any, T]) -> T:
        return asyncio.run_coroutine_threadsafe(work, self._loop).result()


_the_loop = functools.cache(_Loop)


def _load_lightrag(folder: Path) -> Any:
    """Import LightRAG from an empty folder: on import it reads any `.env` file in the current one."""
    if "lightrag" not in sys.modules:
        before = Path.cwd()
        os.chdir(folder)
        try:
            import lightrag
        finally:
            os.chdir(before)
    import lightrag

    for name in ("lightrag", "nano-vectordb"):
        logger = logging.getLogger(name)
        if _only_errors not in logger.filters:  # LightRAG changes the level itself, but leaves filters alone.
            logger.addFilter(_only_errors)
    return lightrag


def _only_errors(record: logging.LogRecord) -> bool:
    """The other messages are long and can contain what the user asked."""
    return record.levelno >= logging.ERROR


class Graph:
    """One index folder. Open it, then `fill` it once or `search` it many times.

    LightRAG keeps one copy per workspace in memory, whatever its folder, and holds on to it when opening
    fails. So every index needs a workspace of its own. A `temporary` folder is removed on closing.
    """

    def __init__(self, folder: Path, embedder: Embedder, workspace: str, *, temporary: bool = False) -> None:
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        lightrag = _load_lightrag(folder)
        from lightrag.utils import EmbeddingFunc, Tokenizer

        async def embed(texts: list[str], context: str = "document", **_: Any) -> NDArray[np.float32]:
            work = embedder.queries if context == "query" else embedder.passages
            return await asyncio.to_thread(work, list(texts))

        self._embedder = embedder
        self._temporary = folder if temporary else None
        self._param: Callable[..., Any] = lightrag.QueryParam
        # Every limit is given here, because LightRAG would otherwise take them from the environment.
        self._rag: Any = lightrag.LightRAG(
            working_dir=str(folder),
            workspace=workspace,
            kv_storage="JsonKVStorage",
            vector_storage="NanoVectorDBStorage",
            graph_storage="NetworkXStorage",
            doc_status_storage="JsonDocStatusStorage",
            tokenizer=Tokenizer("characters", _Characters()),
            llm_model_func=_no_language_model,
            enable_llm_cache=False,
            embedding_func=EmbeddingFunc(
                embedding_dim=embedder.dimension,
                func=embed,
                model_name=embedder.name,
                supports_asymmetric=True,
            ),
            embedding_batch_num=64,
            embedding_func_max_async=2,
            default_embedding_timeout=600,
            cosine_better_than_threshold=0.2,
        )
        try:
            self._run(self._rag.initialize_storages())
        except Exception:
            with contextlib.suppress(Exception):
                self.close()  # Otherwise LightRAG holds the workspace for ever.
            raise

    def _run(self, work: Awaitable[T]) -> T:
        async def wait() -> T:
            return await work

        # LightRAG prints a few messages. On a stdio server only the protocol may use standard output.
        with contextlib.redirect_stdout(sys.stderr):
            return _the_loop().run(wait())

    def close(self) -> None:
        try:
            self._run(self._rag.finalize_storages())
        finally:
            if self._temporary:
                shutil.rmtree(self._temporary, ignore_errors=True)

    def fill(self, corpus: Corpus) -> None:
        self._run(self._rag.ainsert_custom_kg(graph_data(corpus)))

    @staticmethod
    def texts(corpus: Corpus) -> list[str]:
        """The texts `fill` turns into vectors. LightRAG holds a lock for the whole process while it waits for
        them, so they should be stored beforehand."""
        data = graph_data(corpus)
        return [
            *(chunk["content"] for chunk in data["chunks"]),
            *(f"{entity['entity_name']}\n{entity['description']}" for entity in data["entities"]),
            *(
                f"{relation['keywords']}\t{relation['src_id']}\n{relation['tgt_id']}\n{relation['description']}"
                for relation in data["relationships"]
            ),
        ]

    def search(self, query: str, keywords: list[str]) -> tuple[list[str], list[str]]:
        """Two lists of passage ids, best first: matching passages, and lead passages of matching concepts."""
        text = " ".join([query, *keywords])
        words = keywords or [query]
        topics = [text, *keywords]
        # LightRAG embeds these three texts. When that fails it goes on without them, so it is done first here
        # and LightRAG gets the stored vectors.
        self._embedder.queries(list(dict.fromkeys([text, ", ".join(words), ", ".join(topics)])))
        param = self._param(
            mode="mix",
            only_need_context=True,
            ll_keywords=words,
            hl_keywords=topics,
            top_k=_CANDIDATES,
            chunk_top_k=_CANDIDATES,
            max_entity_tokens=20_000,  # These three are characters.
            max_relation_tokens=20_000,
            max_total_tokens=200_000,
            enable_rerank=False,
        )
        data = self._run(self._rag.aquery_data(text, param=param)).get("data") or {}
        passages, concepts = (
            list(dict.fromkeys(str(entry["file_path"]) for entry in data.get(part) or []))
            for part in ("chunks", "entities")
        )
        return passages, concepts


def graph_data(corpus: Corpus) -> dict[str, Any]:
    """The corpus in the form LightRAG takes. The id of a passage travels as its file path."""
    concepts = {concept.name: concept for concept in corpus.concepts}
    names = {_key(alias): name for name, concept in concepts.items() for alias in concept.aliases}
    names |= {_key(name): name for name in concepts}
    entities = []
    relations: dict[tuple[str, str], dict[str, Any]] = {}
    for concept in corpus.concepts:
        lead = concept.passages[0]
        others = f" Istilah lain: {'; '.join(concept.aliases)}." if concept.aliases else ""
        entities.append(
            {
                "entity_name": concept.name,
                "entity_type": "Konsep",
                "description": f"{others.strip()} {concept.summary}".strip(),
                "source_id": lead,
                "file_path": lead,
            }
        )
        for other in concept.related:
            target = names.get(_key(other))
            if target and target != concept.name:
                first, second = sorted((concept.name, target))
                relations[first, second] = {
                    "src_id": first,
                    "tgt_id": second,
                    "keywords": "terkait",
                    "description": f"{first} dan {second} dipakai bersama atau sering tertukar.",
                    "source_id": lead,
                    "file_path": lead,
                }
    return {
        "chunks": [_chunk(passage) for passage in corpus.passages],
        "entities": entities,
        "relationships": list(relations.values()),
    }


def _chunk(passage: Passage) -> dict[str, str]:
    return {"content": passage.indexed, "source_id": passage.id, "file_path": passage.id}


def _key(name: str) -> str:
    return " ".join(name.lower().split())

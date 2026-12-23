from __future__ import annotations

import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Sequence
from pathlib import Path

import pytest

from acuandata_library import embedding, library, publications
from acuandata_library.corpus import read_knowledge
from acuandata_library.errors import LibraryError, ServiceError
from acuandata_library.graph import Graph
from acuandata_library.library import Library, Models, default_models, merge
from acuandata_library.vectors import Store, StoredEmbedder
from conftest import IMPRINT, FakeEmbedder, Make, pdf

QUESTION = "apa itu garis kemiskinan"


class FakeReranker:
    """Puts the shortest passage first."""

    def __init__(self) -> None:
        self.calls = 0
        self.broken: LibraryError | None = None

    def rerank(self, query: str, passages: Sequence[str]) -> list[float]:
        self.calls += 1
        if self.broken:
            raise self.broken
        return [-float(len(passage)) for passage in passages]


def outage(seconds: float = 300) -> ServiceError:
    return ServiceError("The service is down.", "Later.", until=time.time() + seconds, model="x")


def test_a_result_can_be_cited_and_leads_to_the_tables(make: Make) -> None:
    result = make(FakeEmbedder()).search(QUESTION, ["garis kemiskinan"])
    first = result["passages"][0]
    assert first["section"] == "Kemiskinan > Garis Kemiskinan"
    assert first["sources"] == ['BPS, "Kemiskinan Makro", https://www.bps.go.id/a (diakses 2026-12-23)']
    assert result["concepts"][0]["tables"] == ["var:0000:182", "var:0000:195"]
    assert result["method"] == "keywords and LightRAG with model fake"
    assert result["warnings"] == [
        "Passages without sources are guidance written for AcuanData. Do not cite them."
    ]


def test_limit_and_nothing_found(make: Make) -> None:
    found = make(FakeEmbedder())
    assert len(found.search(QUESTION, limit=1)["passages"]) == 1
    broken = FakeEmbedder("broken")
    broken.broken = outage()
    nothing = make(broken).search("zzz")
    assert nothing["passages"] == []
    assert any("Nothing found" in warning for warning in nothing["warnings"])


def test_a_name_inside_a_question_counts_and_the_longer_name_wins(make: Make, knowledge: Path) -> None:
    (knowledge / "harga.md").write_text(
        "## Inflasi\n\nInflasi umum, inflasi, inflasi.\n\n## Inflasi Inti\n\nTanpa harga bergejolak.\n"
    )
    broken = FakeEmbedder("broken")
    broken.broken = outage()
    found = make(broken)
    first = [
        found.search(q)["passages"][0]["section"] for q in ("Kenapa TPT naik?", "Apakah inflasi inti turun?")
    ]
    assert first == ["Ketenagakerjaan > Tingkat Pengangguran Terbuka (TPT)", "harga > Inflasi Inti"]


def test_pages_of_publications_are_not_hidden_by_notes(make: Make, knowledge: Path, tmp_path: Path) -> None:
    notes = "".join(f"## Garis Kemiskinan {n}\n\nCara menghitung garis kemiskinan.\n\n" for n in range(40))
    (knowledge / "banyak.md").write_text(notes, encoding="utf-8")
    found = make(FakeEmbedder())
    file = tmp_path / "p.pdf"
    file.write_bytes(pdf([[*IMPRINT, "Bab 1"], ["Garis kemiskinan dihitung dari 52 komoditas makanan."] * 5]))
    publications.add(
        file,
        found.publications,
        title="Kemiskinan Makro",
        source="https://www.bps.go.id/p",
    )
    pages = [passage["page"] for passage in found.search(QUESTION, ["garis kemiskinan"], limit=4)["passages"]]
    assert pages[:2] == [None, 2]


def test_an_empty_library_says_what_to_do(tmp_path: Path) -> None:
    empty = Library([tmp_path / "missing"], tmp_path / "d", tmp_path / "c", Models([]))
    with pytest.raises(LibraryError, match="empty"):
        empty.search("x")
    empty.prepare()
    assert empty.status()["passages"] == 0


def test_a_changed_file_is_searched_at_once_and_only_its_passages_are_embedded(
    make: Make, knowledge: Path
) -> None:
    embedder = FakeEmbedder()
    found = make(embedder)
    found.search(QUESTION)
    before = embedder.passage_count
    file = knowledge / "tenaga-kerja.md"
    file.write_text(
        file.read_text() + "\n## Upah Buruh\nTabel: var:0000:1521\n\nImbalan yang diterima buruh.\n"
    )
    result = found.search("upah buruh")
    assert result["passages"][0]["section"] == "Ketenagakerjaan > Upah Buruh"
    assert embedder.passage_count - before == 2  # The passage and its concept.
    file.unlink()
    sections = [passage["section"] for passage in found.search("upah buruh pengangguran")["passages"]]
    assert not any("Ketenagakerjaan" in section for section in sections)


def test_a_restart_uses_the_stored_index(make: Make) -> None:
    make(FakeEmbedder()).search(QUESTION)
    again = FakeEmbedder()
    result = make(again).search("pertanyaan lain")
    assert "LightRAG" in result["method"]
    assert again.passage_count == 0


def test_a_repeated_question_costs_no_request(make: Make) -> None:
    embedder, reranker = FakeEmbedder(), FakeReranker()
    found = make(embedder, reranker=reranker)
    first = found.search(QUESTION, ["GK"])
    assert (embedder.query_calls, reranker.calls) == (1, 1)
    assert found.search(QUESTION, ["GK"]) == first
    assert make(embedder, reranker=reranker).search(QUESTION, ["GK"]) == first
    assert (embedder.query_calls, reranker.calls) == (1, 1)


def test_the_reranker_decides_the_order_and_may_fail(make: Make) -> None:
    reranker = FakeReranker()
    found = make(FakeEmbedder(), reranker=reranker)
    result = found.search(QUESTION)
    assert result["method"].endswith("sorted by the reranker")
    lengths = [len(passage["section"] + passage["text"]) for passage in result["passages"]]
    assert lengths == sorted(lengths)
    reranker.broken = outage()
    result = found.search("garis kemiskinan makanan")
    assert "reranker" not in result["method"]
    assert "The service is down. Later." in result["warnings"]


def test_the_next_model_steps_in_and_the_first_one_returns(make: Make) -> None:
    first, second = FakeEmbedder("first"), FakeEmbedder("second", dimension=32)
    found = make(first, second)
    first.broken = outage(1)
    result = found.search(QUESTION, ["garis kemiskinan"])
    assert result["method"] == "keywords and LightRAG with model second"
    assert result["warnings"][0] == "The service is down. Later."
    assert result["passages"][0]["section"] == "Kemiskinan > Garis Kemiskinan"
    first.broken = None
    time.sleep(1.1)
    found.prepare()
    assert found.search(QUESTION)["method"] == "keywords and LightRAG with model first"
    first.broken = outage()  # Now it fails while searching, not while preparing.
    assert found.search("pertanyaan baru")["method"] == "keywords and LightRAG with model second"


def test_words_still_work_when_every_model_fails(make: Make) -> None:
    broken = FakeEmbedder()
    broken.broken = LibraryError("No model.", "Install it.")
    found = make(broken)
    result = found.search("batas miskin")
    assert result["passages"][0]["section"] == "Kemiskinan > Garis Kemiskinan"
    assert result["method"] == "keywords"
    assert any("Only keyword search" in warning for warning in result["warnings"])
    assert found.status()["indexes"][0]["problem"] == "No model. Install it."
    with pytest.raises(LibraryError, match="No model"):
        found.prepare()


def test_a_slow_index_does_not_hold_up_the_answer(make: Make) -> None:
    class Slow(FakeEmbedder):
        gate = threading.Event()

        def passages(self, texts: Sequence[str]) -> embedding.Vectors:
            self.gate.wait(30)
            return super().passages(texts)

    slow = Slow()
    found = make(slow)
    started = time.monotonic()
    result = found.search(QUESTION, wait=0.2)
    assert time.monotonic() - started < 5
    assert result["passages"]
    assert "still being prepared" in result["warnings"][0]
    slow.gate.set()
    assert "LightRAG" in found.search(QUESTION)["method"]


def test_a_service_that_does_not_answer_does_not_keep_the_application_open(
    knowledge: Path, tmp_path: Path
) -> None:
    program = """
import sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from conftest import FakeEmbedder
from acuandata_library.library import Library, Models
class Silent(FakeEmbedder):
    def passages(self, texts):
        time.sleep(600)
library = Library([Path(sys.argv[2])], Path(sys.argv[3]) / "d", Path(sys.argv[3]) / "c",
                  Models([("model silent", "silent", Silent)]))
print(library.search("garis kemiskinan", ["GK"], wait=1)["method"])
library.close()
"""
    command = [sys.executable, "-c", program, str(Path(__file__).parent), str(knowledge), str(tmp_path)]
    ended = subprocess.run(command, capture_output=True, timeout=100, check=False)
    assert ended.stdout.decode().strip() == "keywords", ended.stderr.decode()
    assert ended.returncode == 0


def test_a_model_that_is_ready_answers_while_the_preferred_one_is_prepared(make: Make) -> None:
    class Slow(FakeEmbedder):
        gate = threading.Event()

        def passages(self, texts: Sequence[str]) -> embedding.Vectors:
            self.gate.wait(30)
            return super().passages(texts)

    second = FakeEmbedder("second")
    make(second).search(QUESTION)
    slow = Slow("slow")
    found = make(slow, second)
    started = time.monotonic()
    assert found.search(QUESTION)["method"] == "keywords and LightRAG with model second"
    assert time.monotonic() - started < 5
    slow.gate.set()
    found.prepare()
    assert found.search(QUESTION)["method"] == "keywords and LightRAG with model slow"


@pytest.mark.parametrize("damage", ["vdb_chunks.json", "graph_chunk_entity_relation.graphml", "everything"])
def test_a_damaged_index_is_made_again(make: Make, tmp_path: Path, damage: str) -> None:
    make(FakeEmbedder()).search(QUESTION)
    folders = list((tmp_path / "library-cache" / "index" / "fake").iterdir())
    assert len(folders) == 1
    damaged = [
        file for file in folders[0].rglob("*") if damage in ("everything", file.name) and file.is_file()
    ]
    assert damaged
    for file in damaged:
        file.write_bytes(b"{broken")
    result = make(FakeEmbedder()).search("batas miskin")
    assert "LightRAG" in result["method"], result["warnings"]
    assert result["passages"][0]["section"] == "Kemiskinan > Garis Kemiskinan"


def test_a_damaged_store_is_made_again(make: Make, tmp_path: Path) -> None:
    make(FakeEmbedder(), reranker=FakeReranker()).search(QUESTION)
    for file in (tmp_path / "library-cache").glob("*.sqlite"):
        file.write_bytes(b"not a database" * 100)
    shutil.rmtree(tmp_path / "library-cache" / "index")
    assert "reranker" in make(FakeEmbedder(), reranker=FakeReranker()).search(QUESTION)["method"]


def test_all_vectors_are_ready_before_lightrag_takes_its_lock(knowledge: Path, tmp_path: Path) -> None:
    corpus = read_knowledge([knowledge])
    embedder = FakeEmbedder()
    stored = StoredEmbedder(embedder, Store(tmp_path / "v.sqlite"))
    stored.passages(Graph.texts(corpus))
    before = embedder.passage_count
    graph = Graph(tmp_path / "g", stored, "test")
    graph.fill(corpus)
    graph.close()
    assert embedder.passage_count == before


def test_no_language_model_is_ever_called(make: Make, monkeypatch: pytest.MonkeyPatch) -> None:
    from acuandata_library import graph

    calls = []

    async def spy(*args: object, **_: object) -> str:
        calls.append(args)
        return ""

    monkeypatch.setattr(graph, "_no_language_model", spy)
    make(FakeEmbedder()).search(QUESTION, ["garis kemiskinan"])
    assert calls == []


def test_two_servers_can_prepare_the_same_index_at_once(knowledge: Path, tmp_path: Path) -> None:
    program = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from conftest import FakeEmbedder
from acuandata_library.library import Library, Models
library = Library([Path(sys.argv[2])], Path(sys.argv[3]) / "d", Path(sys.argv[3]) / "c",
                  Models([("model fake", "fake", FakeEmbedder)]))
print(library.search("garis kemiskinan", ["GK"], wait=60)["method"])
library.close()
"""
    command = [sys.executable, "-c", program, str(Path(__file__).parent), str(knowledge), str(tmp_path)]
    running = [subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(3)]
    for process in running:
        output, errors = process.communicate(timeout=100)
        assert output.decode().strip() == "keywords and LightRAG with model fake", errors.decode()
    assert len(list((tmp_path / "c" / "index" / "fake").iterdir())) == 1


def test_searches_can_run_at_the_same_time(make: Make) -> None:
    found = make(FakeEmbedder())
    results: list[str] = []
    threads = [
        threading.Thread(target=lambda n=n: results.append(found.search(f"kemiskinan {n}")["method"]))
        for n in range(8)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(60)
    assert results == ["keywords and LightRAG with model fake"] * 8


def test_old_indexes_are_cleared(make: Make, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import os

    from acuandata_library import index

    folder = tmp_path / "library-cache" / "index" / "fake"
    for age, name in enumerate(("newest", "older", "oldest")):
        (folder / name).mkdir(parents=True)
        os.utime(folder / name, (time.time() - (age + 2) * index._KEEP_SECONDS,) * 2)
    make(FakeEmbedder()).search(QUESTION)
    names = {entry.name for entry in folder.iterdir()}
    assert "newest" in names and len(names) == 2


def test_openrouter_is_used_only_by_choice(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def chosen(value: str) -> list[str]:
        monkeypatch.setenv(library.MODELS_VARIABLE, value)
        return [name for _, name, _ in default_models(tmp_path).embedders]

    with pytest.raises(LibraryError, match="no OpenRouter key"):
        chosen("nemotron")
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-v1-abc")  # A key alone sends nothing.
    for value in ("", "local", "${user_config.models}"):
        assert chosen(value) == ["local"]
        assert default_models(tmp_path).reranker is None
    assert chosen("Nemotron") == ["nemotron", "local"]
    assert default_models(tmp_path).reranker is not None
    with pytest.raises(LibraryError, match="unknown value"):
        chosen("other")


def test_merge_prefers_what_several_lists_agree_on() -> None:
    assert merge([["a", "b", "c"], ["b", "d"]])[0] == "b"
    assert merge([]) == []

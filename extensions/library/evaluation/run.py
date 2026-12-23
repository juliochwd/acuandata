"""Measure how often the search finds the right concept.

    uv run python evaluation/run.py [folder with knowledge files ...]

Every question is asked twice: in everyday words only, and with keywords in the terms of BPS, as the tool
asks for. "expect": "one" means that one of the concepts is enough, "all" that every one is needed.

- questions.json: written for this extension from the list of headings, before the first run.
- publications.json: questions on pages drawn at random from four BPS publications. They are skipped until
  those are added with "acuandata-library add". The next or the previous page counts as found as well.
- traps.json: questions with a wrong assumption in them, written with their answers by the authors of the
  knowledge files, who did not know this search. Only the keywords were added here.

It uses the same models as the server: with an OpenRouter key about 500 requests for a first full run, so set
ACUANDATA_LIBRARY_MODELS=local to stay on this computer. Exits with 1 when a result is below its floor.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from acuandata_library import paths
from acuandata_library.corpus import read_knowledge
from acuandata_library.library import LIMIT, Library, PassageResult

FLOORS = {"questions.json": (0.77, 0.97), "traps.json": (0.90, 0.97), "publications.json": (0.85, 0.95)}


def main() -> int:
    folders = [Path(name) for name in sys.argv[1:]] or paths.knowledge_dirs()
    library = Library(folders, paths.data_dir(), paths.cache_dir())
    known = {concept.name for concept in read_knowledge(folders).concepts}
    known.update(library.status()["publications"])
    library.prepare(lambda line: print(line, file=sys.stderr))
    failed = False
    methods: set[str] = set()
    for name, floors in FLOORS.items():
        every: list[dict[str, Any]] = json.loads(Path(__file__).with_name(name).read_text("utf-8"))
        questions = [
            item for item in every if known.intersection(item.get("concepts", [item.get("publication")]))
        ]
        if len(questions) < len(every):
            print(f"{name}: {len(every) - len(questions)} skipped, because their text is not in the library")
        if not questions:
            continue
        for label, floor in zip(("everyday words", "with keywords"), floors, strict=True):
            missed = []
            for item in questions:
                keywords = item["keywords"] if label == "with keywords" else []
                result = library.search(item["question"], keywords, wait=60)
                methods.add(result["method"])
                if not _good(item, result["passages"]):
                    missed.append(item["question"])
            total = len(questions)
            hits = total - len(missed)
            failed |= hits < floor * total
            print(f"{name}, {label}: {hits} of {total} among the first {LIMIT} (floor {floor:.0%})")
            for question in missed:
                print(f"    missed: {question}")
    print("method:", "; ".join(sorted(methods)))
    library.close()
    return int(failed)


def _good(item: dict[str, Any], passages: list[PassageResult]) -> bool:
    if "page" in item:
        near = range(item["page"] - 1, item["page"] + 2)
        return any(p["document"] == item["publication"] and p["page"] in near for p in passages)
    sections = " | ".join(passage["section"] for passage in passages)
    found = [concept in sections for concept in item["concepts"]]
    return all(found) if item["expect"] == "all" else any(found)


if __name__ == "__main__":
    sys.exit(main())

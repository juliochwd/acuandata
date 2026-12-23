"""Keyword search (BM25). It needs no model, so it also works before the model is installed."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from collections.abc import Sequence

_STOP = frozenset(
    """
    ada adalah agar akan antara apa apakah atas atau bagaimana bagi bahwa berapa beda bisa bukan dalam
    dan dari dengan di hal harus ini itu jika juga kalau karena ke kenapa kita lebih maka mana mengapa
    menurut oleh pada para saat saja sama saya sebagai sebuah seperti serta setiap sudah suatu tersebut
    tiap tidak untuk yaitu yang a an and are as at be by for from how in is it of on or that the this to
    what when which why with
    """.split()  # noqa: SIM905 - easier to read than a list
)


def words(text: str) -> list[str]:
    return [word for word in re.findall(r"[^\W_]+", text.lower()) if word not in _STOP]


class BM25:
    def __init__(self, texts: Sequence[str], k1: float = 1.2, b: float = 0.6) -> None:
        self._k1 = k1
        self._postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        lengths = []
        for index, text in enumerate(texts):
            counts = Counter(words(text))
            lengths.append(sum(counts.values()))
            for word, count in counts.items():
                self._postings[word].append((index, count))
        average = sum(lengths) / len(lengths) if lengths else 1.0
        self._norms = [k1 * (1 - b + b * length / max(average, 1e-9)) for length in lengths]

    def search(self, query: str, limit: int) -> list[int]:
        """Indexes of the best texts, best first. Texts without any of the words are left out."""
        scores: dict[int, float] = defaultdict(float)
        for word in set(words(query)):
            entries = self._postings.get(word, [])
            weight = math.log(1 + (len(self._norms) - len(entries) + 0.5) / (len(entries) + 0.5))
            for index, count in entries:
                scores[index] += weight * count * (self._k1 + 1) / (count + self._norms[index])
        return sorted(scores, key=lambda index: (-scores[index], index))[:limit]

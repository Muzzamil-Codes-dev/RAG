"""BM25 (rank_bm25 Okapi, library defaults) over retrieval units, with a contract-aware tokeniser.

The tokeniser keeps what generic tokenisers break: clause numbers ("14.2", "17(b)",
"2.2(a)(ii)", also indexed as the bare section "17", "2.2"), numbers in brackets
("thirty (30)" gives "thirty" and "30"), and amounts ("£500,000" gives "£500000" and
"500000", so a query with or without the currency symbol matches). Words are lowercased,
possessives stripped and a short English stopword list removed. No stemming: R2 is an
untuned baseline.
"""

from __future__ import annotations

import re

import numpy as np

from contract_intel.retrieval.chunking import Chunk

_APOS = chr(0x2019)  # curly apostrophe
_STOPWORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "have",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "were",
        "will",
        "with",
        "which",
        "who",
        "whom",
        "whose",
        "what",
        "when",
        "where",
        "how",
        "does",
        "do",
        "did",
        "can",
        "may",
        "must",
        "shall",
        "should",
        "would",
        "could",
        "under",
        "any",
        "all",
        "each",
    ]
)
_TOKEN = re.compile(
    r"(?P<money>[£$€]\s?\d[\d,]*(?:\.\d+)?)"
    r"|(?P<ref>\d+(?:\.\d+)*(?:\([a-z0-9]{1,4}\))+)"
    r"|(?P<num>\d+(?:\.\d+)+|\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+)"
    r"|(?P<word>[a-z]+(?:['" + _APOS + r"][a-z]+)?)",
    re.IGNORECASE,
)


def contract_tokens(text: str) -> list[str]:
    out: list[str] = []
    for m in _TOKEN.finditer(text):
        kind, value = m.lastgroup, m.group().lower()
        if kind == "money":
            symbol, number = value[0], value[1:].strip().replace(",", "")
            out += [symbol + number, number]
        elif kind == "ref":
            out += [value, value.split("(", 1)[0]]
        elif kind == "num":
            out.append(value.replace(",", ""))
        else:
            word = re.sub("['" + _APOS + "]s$", "", value)
            if word not in _STOPWORDS:
                out.append(word)
    return out


class BM25Index:
    """Okapi BM25 over all units of the corpus; within-contract search filters the scores.

    IDF is computed over the whole split corpus in both scopes, so a unit's score does not
    depend on which scope asked for it.
    """

    def __init__(self, chunks: list[Chunk]) -> None:
        from rank_bm25 import BM25Okapi

        self.chunks = chunks
        self._bm25 = BM25Okapi([contract_tokens(c.text) for c in chunks])
        self._rows: dict[str, np.ndarray] = {}
        for cid in {c.contract_id for c in chunks}:
            self._rows[cid] = np.array(
                [i for i, c in enumerate(chunks) if c.contract_id == cid], dtype=np.int64
            )

    def search(
        self, query: str, k: int, contract_id: str | None = None
    ) -> list[tuple[Chunk, float]]:
        scores = np.asarray(self._bm25.get_scores(contract_tokens(query)), dtype=np.float64)
        rows = (
            self._rows.get(contract_id, np.array([], dtype=np.int64))
            if contract_id
            else (np.arange(len(self.chunks)))
        )
        order = sorted(rows.tolist(), key=lambda i: (-round(float(scores[i]), 9), i))[:k]
        return [(self.chunks[i], float(scores[i])) for i in order]

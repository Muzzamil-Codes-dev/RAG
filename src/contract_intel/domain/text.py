"""Finding quotes and clauses in contract text, by one rule everywhere.

Serving, validation and evaluation all use these, so a quote that passes the check on a
served answer is a quote that the evaluation also accepts. Matching ignores what PDF viewers
and EDGAR conversions change: whitespace, curly quotes, dashes, the U+037E semicolon
lookalike, soft hyphens and hyphenated line breaks.
"""

from __future__ import annotations

from contract_intel.domain.models import Clause

_CHAR_MAP = {
    **dict.fromkeys(map(chr, (0x201C, 0x201D, 0x201E, 0x00AB, 0x00BB)), '"'),
    **dict.fromkeys(map(chr, (0x2018, 0x2019, 0x201A, 0x2032)), "'"),
    **dict.fromkeys(map(chr, (0x2013, 0x2014, 0x2212)), "-"),
    chr(0x037E): ";",
}
_SOFT_HYPHEN = chr(0x00AD)


def normalise_with_map(s: str) -> tuple[str, list[int]]:
    """Normalised text plus, for each output char, its index in `s`."""
    out: list[str] = []
    idx: list[int] = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == _SOFT_HYPHEN:
            i += 1
            continue
        if c == "-" and out and out[-1].islower():
            j = i + 1
            while j < n and s[j] in " \t":
                j += 1
            if j < n and s[j] == "\n":
                k = j + 1
                while k < n and s[k].isspace():
                    k += 1
                if k < n and s[k].islower():
                    i = k  # "agree-\nment" -> "agreement"
                    continue
        c = _CHAR_MAP.get(c, c)
        if c.isspace():
            if out and out[-1] != " ":
                out.append(" ")
                idx.append(i)
            i += 1
            continue
        out.append(c)
        idx.append(i)
        i += 1
    if out and out[-1] == " ":
        out.pop()
        idx.pop()
    return "".join(out), idx


def normalise_for_match(s: str) -> str:
    return normalise_with_map(s)[0]


def _subtree_ends(clauses: list[Clause]) -> dict[str, int]:
    """Each clause's char end including its descendants (parents hold only their own text)."""
    ends = {c.clause_id: c.char_end for c in clauses}
    for c in sorted(clauses, key=lambda c: -c.level):
        if c.parent_id in ends:
            ends[c.parent_id] = max(ends[c.parent_id], ends[c.clause_id])
    return ends


def quote_span(text: str, quote: str) -> tuple[int, int] | None:
    """[start, end) of the first normalised match of `quote` in `text`, in raw offsets."""
    spans = quote_spans(text, quote, limit=1)
    return spans[0] if spans else None


def quote_spans(text: str, quote: str, limit: int | None = None) -> list[tuple[int, int]]:
    """Every normalised match of `quote` in `text` as raw [start, end) offsets."""
    norm, idx = normalise_with_map(text)
    q = normalise_for_match(quote)
    spans: list[tuple[int, int]] = []
    pos = norm.find(q) if q else -1
    while pos >= 0 and (limit is None or len(spans) < limit):
        spans.append((idx[pos], idx[pos + len(q) - 1] + 1))
        pos = norm.find(q, pos + 1)
    return spans


def clause_for_span(span: tuple[int, int], clauses: list[Clause]) -> Clause | None:
    """Deepest clause whose subtree holds the whole span."""
    start, end = span
    reach = _subtree_ends(clauses)
    holders = [c for c in clauses if c.char_start <= start and end - 1 < reach[c.clause_id]]
    return max(holders, key=lambda c: c.level) if holders else None


def subtree_span(clause: Clause, clauses: list[Clause]) -> tuple[int, int]:
    """[start, end) of a clause including its descendants."""
    return clause.char_start, _subtree_ends(clauses)[clause.clause_id]

"""Deterministic query normalisation for within-contract search (R0q).

Within one contract, words that identify the contract (its ID, title and party names)
carry no information about which clause answers the question; they pull the title or
preamble chunk instead. normalise_query removes them. This is not query rewriting: no
new text is generated, and the identity strings come only from manifest data
(data/manifest.csv columns title and party_names, built by scripts/build_contract_identity.py).

derive_party_names turns CUAD "Parties" annotations into strippable names by a fixed rule:
quoted aliases are split out; descriptive sentences are dropped; corporate suffixes and
parentheticals are removed; a legal name (one that carried a suffix) keeps its core form;
any other name, and every shorter prefix of a core form, is kept only if it contains a
token that is rare across CUAD (document frequency at most RARE_DF), so role words such as
"Customer" or "Service Provider" never qualify. Prefixes must have at least two tokens.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Sequence

RARE_DF = 0.01
MAX_NAME_TOKENS = 8
_SUFFIXES = {
    "inc", "llc", "l", "c", "ltd", "limited", "corporation", "corp", "co", "company", "sa", "s",
    "a", "gmbh", "kg", "pte", "pty", "plc", "ag", "lp", "p",
}  # fmt: skip
_DESCRIPTIVE = re.compile(r"\b(referred|parties|party|herein|hereinafter|collectively)\b", re.I)
_TOKEN = re.compile(r"[a-z0-9&]+")


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def _candidates(raw: str) -> list[str]:
    raw = re.sub(r"\([^)]*\)", " ", raw)
    quoted = re.findall(r"[\"“”']([^\"“”']+)[\"“”']", raw)
    return quoted if quoted else [raw]


def derive_party_names(cuad_parties: Iterable[str], df: Callable[[str], float]) -> list[str]:
    names: set[str] = set()
    for raw in cuad_parties:
        if _DESCRIPTIVE.search(raw):
            continue
        for cand in _candidates(raw):
            toks = _tokens(cand)
            if toks[:1] == ["the"]:
                toks = toks[1:]
            if not toks or len(toks) > MAX_NAME_TOKENS:
                continue
            core = list(toks)
            while len(core) > 1 and core[-1] in _SUFFIXES:
                core.pop()
            legal = len(core) < len(toks)

            def rare(seq: Sequence[str]) -> bool:
                return any(df(t) <= RARE_DF for t in seq if t != "&")

            if legal:
                names.update({" ".join(toks), " ".join(core)})
            elif rare(core):
                names.add(" ".join(core))
            # Prefixes of two or more tokens only: a lone first word can be ordinary content
            # in that contract ("Solar" in a solar-plant O&M agreement). Single-word names
            # come only from CUAD's own standalone aliases ("PNC", "Fonterra").
            for n in range(2, len(core)):
                prefix = core[:n]
                if prefix[-1] != "&" and rare(prefix):
                    names.add(" ".join(prefix))
    return sorted(names)


def _pattern(phrase: str) -> re.Pattern[str]:
    toks = _tokens(phrase)
    body = r"[\W_]*".join(re.escape(t) for t in toks)
    article = r"(?:\b(?:the|a|an)\s+)?"
    possessive = "(?:['" + chr(0x2019) + "]s)?"  # straight or curly apostrophe
    return re.compile(rf"{article}(?<![a-z0-9]){body}{possessive}(?![a-z0-9])", re.I)


_LINKS = r"between|and|or|of|under|with|to|in|for"
_CLEANUPS = [
    (re.compile(r"\s{2,}"), " "),
    (re.compile(r"\b(and|or)\s+(?=[?.,;:]|$)", re.I), ""),  # "PNC and ?" -> "?"
    (re.compile(r"\b(in|between|of|for|to|with|under)\s+(and|or)\s+", re.I), r"\1 "),
    (re.compile(rf"\b({_LINKS})\s+(?=[?.,;:]|$)", re.I), ""),
    (re.compile(r"\b(the|a|an)\s+(?=[?.,;:]|$)", re.I), ""),
    (re.compile(r"\s+([?.,;:])"), r"\1"),
]


def normalise_query(
    query: str,
    contract_id: str,
    titles: Sequence[str],
    party_names: Sequence[str],
    request_contract_ids: Sequence[str] = (),
) -> str:
    """Remove the selected contract's own ID, titles and party names from `query`.

    `request_contract_ids` are the contract IDs the request itself names (both IDs of a
    comparison); they carry no clause information within either contract, so they are
    stripped too (R3bq).
    """
    phrases = sorted(
        {contract_id, *request_contract_ids, *titles, *party_names}, key=lambda p: -len(p)
    )
    out = query

    def strip(m: re.Match[str]) -> str:
        # Keep a name inside a Title Case defined term ("Treated Integra Product").
        before = re.search(r"(\w+)\W*$", m.string[: m.start()])
        after = re.match(r"\W*(\w+)", m.string[m.end() :])
        if before and after and before.group(1)[:1].isupper() and after.group(1)[:1].isupper():
            return m.group(0)
        return " "

    for phrase in phrases:
        if _tokens(phrase):
            out = _pattern(phrase).sub(strip, out)
    if out == query:
        return query
    for _ in range(3):
        for pattern, repl in _CLEANUPS:
            out = pattern.sub(repl, out)
    out = out.strip()
    return out if _tokens(out) else query

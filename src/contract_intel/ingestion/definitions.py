"""Rule-based extraction of defined terms.

Two families:
- explicit: "X" means / shall mean / has the meaning / refers to / - / : <definition>
- parenthetical: ... (the "X"), (hereinafter "X"), ("X") -- the definition is the text
  leading up to the parenthesis within the same sentence.
Curly and straight single/double quotes are accepted. Explicit bodies extend to
the next recognised definition or clause end. Unparenthesised hereinafter aliases
and clause-initial unquoted terms with explicit defining verbs are also supported.
"""

from __future__ import annotations

import re

from contract_intel.domain.models import Clause, Definition

_OPEN = '"' + chr(0x201C) + chr(39) + chr(0x2018)
_CLOSE = '"' + chr(0x201D) + chr(39) + chr(0x2019)
_DASHES = "-" + chr(0x2013) + chr(0x2014)
_TERM = rf"(?:the\s+)?(?P<term>[A-Z0-9][^{_OPEN}{_CLOSE}]{{0,80}}?)"

_EXPLICIT_RE = re.compile(
    rf"[{_OPEN}]{_TERM}[{_CLOSE}]\s*,?\s*"
    r"(?P<verb>shall\s+mean|means|shall\s+have\s+the\s+meaning|has\s+the\s+meaning"
    rf"|shall\s+refer\s+to|refers\s+to|[{_DASHES}:])\s+",
    re.DOTALL,
)
_PAREN_RE = re.compile(
    r"\(\s*(?:the\s+|each\s+(?:a|an)\s+|collectively,?\s+(?:the\s+)?"
    r"|individually,?\s+(?:a|an|the)\s+|hereinafter(?:\s+referred\s+to\s+as)?,?\s*(?:the\s+)?)?"
    rf"[{_OPEN}]{_TERM}[{_CLOSE}]\s*\)"
)
# Only a capitalised term at the start of a clause/line, not ordinary prose.
_UNQUOTED_RE = re.compile(
    r"^(?:\([a-z0-9]+\)\s*|\d+(?:\.\d+)*\.?\s+)?"
    r"(?!(?:The|This|Each|A|An)\s)(?P<term>[A-Z][A-Za-z]*(?:[ \t]+[A-Z][A-Za-z]*){0,5})"
    r"\s+(?P<verb>means|shall\s+mean|refers\s+to)\s+",
    re.MULTILINE,
)
_ALIAS_RE = re.compile(
    r"\bhereinafter(?:\s+referred\s+to\s+as)?,?\s*(?:the\s+)?"
    rf"[{_OPEN}]{_TERM}[{_CLOSE}]"
)
_KEEP_VERB = re.compile(r"(shall\s+have|has)\s+the\s+meaning")
_BOUNDARY_RE = re.compile(r"(\S+)[.;]\s")
_ABBREVIATIONS = {
    "inc",
    "ltd",
    "co",
    "corp",
    "llc",
    "plc",
    "l.p",
    "n.v",
    "s.a",
    "b.v",
    "no",
    "nos",
    "mr",
    "ms",
    "dr",
    "st",
    "u.s",
    "e.g",
    "i.e",
    "etc",
    "sec",
    "s",
}
_CONTEXT_CHARS = 300


def _squash(s: str) -> str:
    return " ".join(s.split())


def _context_before(text: str, end: int) -> str:
    """The sentence leading up to `end`; abbreviations like "Inc." do not end it."""
    start = max(0, end - _CONTEXT_CHARS)
    window = text[start:end]
    cut = 0 if start == 0 else window.find(" ") + 1  # never start mid-word
    for m in _BOUNDARY_RE.finditer(window):
        token = m.group(1).strip("()\"',").lower()
        if token not in _ABBREVIATIONS and len(token) > 1:
            cut = m.end()
    return _squash(window[cut:])


def extract_definitions(clauses: list[Clause]) -> list[Definition]:
    out: list[Definition] = []
    for c in clauses:
        found: list[tuple[int, str, str]] = []
        explicit = sorted(
            [*_EXPLICIT_RE.finditer(c.text), *_UNQUOTED_RE.finditer(c.text)],
            key=lambda m: m.start(),
        )
        aliases = list(_PAREN_RE.finditer(c.text))
        aliases += [
            m
            for m in _ALIAS_RE.finditer(c.text)
            if not any(p.start() <= m.start() < p.end() for p in aliases)
        ]
        boundaries = sorted(m.start() for m in [*explicit, *aliases])
        for m in explicit:
            end = next((b for b in boundaries if b >= m.end()), len(c.text))
            body = c.text[m.end() : end].strip()
            if _KEEP_VERB.fullmatch(m.group("verb")):
                body = f"{m.group('verb')} {body}"
            found.append((m.start(), _squash(m.group("term")), _squash(body)))
        for m in aliases:
            context = _context_before(c.text, m.start()).rstrip(", ")
            found.append((m.start(), _squash(m.group("term")), context))

        seen: set[str] = set()
        for _, term, definition in sorted(found):
            if term in seen or not definition:
                continue
            seen.add(term)
            out.append(
                Definition(
                    contract_id=c.contract_id,
                    term=term,
                    definition_text=definition,
                    source_clause_id=c.clause_id,
                )
            )
    return out

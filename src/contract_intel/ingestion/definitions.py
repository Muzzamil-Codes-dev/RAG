"""Rule-based extraction of defined terms.

Two families:
- explicit: "X" means / shall mean / has the meaning / refers to / - / : <definition>
- parenthetical: ... (the "X"), (hereinafter "X"), ("X") -- the definition is the text
  leading up to the parenthesis within the same sentence.
Curly and straight quotes are both accepted.
"""

from __future__ import annotations

import re

from contract_intel.domain.models import Clause, Definition

_OPEN = '"' + chr(0x201C)
_CLOSE = '"' + chr(0x201D)
_DASHES = "-" + chr(0x2013) + chr(0x2014)
_TERM = rf"(?:the\s+)?(?P<term>[A-Z0-9][^{_OPEN}{_CLOSE}]{{0,80}}?)"

_EXPLICIT_RE = re.compile(
    rf"[{_OPEN}]{_TERM}[{_CLOSE}]\s*,?\s*"
    r"(?P<verb>shall\s+mean|means|shall\s+have\s+the\s+meaning|has\s+the\s+meaning"
    rf"|shall\s+refer\s+to|refers\s+to|[{_DASHES}:])\s+"
    r"(?P<body>.{1,1500}?[.;](?=\s|$)|.{1,1500}$)",
    re.DOTALL,
)
_PAREN_RE = re.compile(
    r"\(\s*(?:the\s+|each\s+(?:a|an)\s+|collectively,?\s+(?:the\s+)?"
    r"|individually,?\s+(?:a|an|the)\s+|hereinafter(?:\s+referred\s+to\s+as)?,?\s*(?:the\s+)?)?"
    rf"[{_OPEN}]{_TERM}[{_CLOSE}]\s*\)"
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
        for m in _EXPLICIT_RE.finditer(c.text):
            body = m.group("body")
            if _KEEP_VERB.fullmatch(m.group("verb")):
                body = f"{m.group('verb')} {body}"
            found.append((m.start(), _squash(m.group("term")), _squash(body)))
        for m in _PAREN_RE.finditer(c.text):
            found.append((m.start(), _squash(m.group("term")), _context_before(c.text, m.start())))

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

"""Deterministic answer validation, in the order CLAUDE.md fixes:

schema -> every claim cited -> quote is a (normalised) substring of its cited clause ->
every number in the answer and claims appears in a cited quote (clause references and
contract IDs are identifiers, not numbers) -> status consistency.

Each check returns readable failure strings; an empty list means the answer passed. The
failures are also the feedback for the single retry. The LLM entailment judge that
follows in CLAUDE.md is not part of G0.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from pydantic import ValidationError

from contract_intel.evaluation.gold import normalise_for_match
from contract_intel.generation.schema import Answer

_UNITS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19,
}  # fmt: skip
_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90,
}  # fmt: skip
_WORD_NUMBER = re.compile(
    r"\b(?:("
    + "|".join(_TENS)
    + r")(?:[\s-]("
    + "|".join(_UNITS)
    + r"))?|("
    + "|".join(_UNITS)
    + r")|(hundred))\b",
    re.IGNORECASE,
)
_DIGITS = re.compile(r"\d[\d,]*(?:\.\d+)?")

# Clause references and contract IDs are identifiers, not values, so they are removed before
# numbers are extracted from the answer. Values stay checked: a reference list item followed
# by a unit word ("Clause 4 and 30 days") is a duration, and a bare clause number used with
# %, a currency sign or a magnitude word ("14.2%", "14.2 million") is a value.
_CONTRACT_ID = re.compile(r"\b[CU]\d{3}\b")
_SUFFIX = r"(?:\((?:[a-z]{1,4}|[A-Z]|\d{1,2})\))"  # (b), (ii), (B), (1): no space before
# Letters and roman numerals stay case-sensitive inside the case-insensitive pattern.
_REF_ID = (
    r"(?:(?-i:[A-Z])\s+)?"
    rf"(?:\d+(?:\.\d+)*{_SUFFIX}*|(?-i:[IVXLC]+)\b|(?-i:[A-Z])\b{_SUFFIX}*)"
)
_UNIT = (
    r"(?:%|percent|per\s+cent|days?|business|calendar|working|weeks?|months?|years?|hours?"
    r"|minutes?|million|m\b|bn\b|billion|thousand|k\b|times|instal+ments?|units?)"
)
_NOT_A_VALUE = rf"(?!{_REF_ID}\s*{_UNIT})"
_REFERENCE = re.compile(
    r"(?:\b(?:clause|section|article|exhibit|schedule|annex|appendix|attachment|paragraph"
    r"|sub-?section|sub-?clause|sub-?paragraph)s?\.?|§§?)\s*"
    rf"{_NOT_A_VALUE}{_REF_ID}(?:\s*(?:,|and|or|to|through|-)\s*{_NOT_A_VALUE}{_REF_ID})*",
    re.IGNORECASE,
)
_SUFFIXED_NUMBER = re.compile(rf"(?<![\w.$£€])\d+(?:\.\d+)*{_SUFFIX}+")  # 6.1(b), 17(b)
_BARE_DOTTED = re.compile(rf"(?<![\w.$£€])\d+(?:\.\d+)+(?![\w.]|\s*{_UNIT})", re.IGNORECASE)


def strip_references(text: str, clause_numbers: Iterable[str] = ()) -> str:
    """Text with clause references and contract IDs removed.

    Removed: "Clause 6(b)", "Sections 3.1 and 3.2", "Article IV", "Exhibit A 6.0", "§ 14.2",
    any number with a parenthesised suffix ("6.1(b)"), contract IDs ("C002"), and a bare
    dotted number ("14.2") only when it is the number of an evidence clause.
    """
    known = set(clause_numbers)
    text = _CONTRACT_ID.sub(" ", text)
    text = _REFERENCE.sub(" ", text)
    text = _SUFFIXED_NUMBER.sub(" ", text)
    return _BARE_DOTTED.sub(lambda m: " " if m.group() in known else m.group(), text)


def clause_number(clause_id: str) -> str:
    """'C001:14.2' -> '14.2'; 'C014:ExhibitA/6.0' -> '6.0'."""
    return clause_id.split(":", 1)[-1].rsplit("/", 1)[-1]


def numbers_in(text: str) -> set[str]:
    """Numeric values in text, normalised: digits without separators, words as digits.

    "thirty (30)" gives {"30"}; "$1,250.50" gives {"1250.50"}. Bare "one" and "hundred"
    are ignored as words (too often non-numeric), but count as digits when written so.
    """
    out: set[str] = set()
    for m in _DIGITS.finditer(text):
        value = m.group().rstrip(",").replace(",", "")
        if value:
            out.add(value)
    for m in _WORD_NUMBER.finditer(text):
        tens, unit, alone, hundred = m.groups()
        if hundred or (alone and alone.lower() == "one"):
            continue
        n = (_TENS[tens.lower()] if tens else 0) + (_UNITS[unit.lower()] if unit else 0)
        if alone:
            n = _UNITS[alone.lower()]
        out.add(str(n))
    return out


def _schema(raw: Mapping[str, Any]) -> tuple[Answer | None, list[str]]:
    try:
        return Answer.model_validate(raw), []
    except ValidationError as err:
        msgs = [f"schema: {'/'.join(map(str, e['loc']))}: {e['msg']}" for e in err.errors()]
        return None, msgs


def validate_answer(
    raw: Mapping[str, Any],
    clause_text: Mapping[str, str],
    contract_ids: Sequence[str] = (),
    absence_rule: bool = False,
) -> list[str]:
    """All failures for one answer; clause_text maps each evidence clause ID to its text.

    contract_ids are the contracts named in the request (two or more for a comparison);
    absence_rule turns on the G0.2 check that absence is stated only through the status.
    """
    ans, failures = _schema(raw)
    if ans is None:
        return failures
    for i, claim in enumerate(ans.claims, 1):
        if not claim.citations:
            failures.append(f"uncited claim {i}: {claim.text[:80]!r}")
    quoted: list[str] = []
    for i, claim in enumerate(ans.claims, 1):
        for c in claim.citations:
            source = clause_text.get(c.clause_id)
            if source is None:
                failures.append(f"unknown clause {c.clause_id} in claim {i}")
            elif normalise_for_match(c.quote) not in normalise_for_match(source):
                failures.append(f"quote not in {c.clause_id} (claim {i}): {c.quote[:80]!r}")
            else:
                quoted.append(c.quote)
    available = set().union(*(numbers_in(q) for q in quoted)) if quoted else set()
    known = [clause_number(cid) for cid in clause_text]
    stated = numbers_in(strip_references(ans.answer, known)).union(
        *(numbers_in(strip_references(c.text, known)) for c in ans.claims)
    )
    for n in sorted(stated - available):
        failures.append(
            f"number not quoted: {n} appears in the answer or claims but in no cited quote"
        )
    failures += _status_failures(ans)
    if absence_rule:
        failures += _absence_failures(ans, contract_ids)
    return failures


def _status_failures(ans: Answer) -> list[str]:
    if ans.status in ("answered", "partially_answered") and not ans.claims:
        return [f"status {ans.status} needs at least one cited claim"]
    if ans.status == "insufficient_evidence" and ans.claims:
        return ["status insufficient_evidence must not carry claims"]
    if ans.status == "conflicting_evidence":
        cited = {c.clause_id for claim in ans.claims for c in claim.citations}
        if len(cited) < 2:
            return ["status conflicting_evidence needs claims citing at least two clauses"]
    return []


# G0.2 absence rule. A statement that the contract or the evidence does not say something is
# a claim of absence, and absence may only be stated through the status. The patterns need
# the document (or the evidence) as the thing that is silent, or a strong "not stated /
# not specified" ending the phrase, so contract content with negations ("Fees do not
# include taxes", "services not specified in Schedule A") is not caught.
_DOC = (
    r"(?:agreement|contract|evidence|excerpts?|clauses?|sections?|provisions?|text|documents?"
    r"|[CU]\d{3}|it)"
)
_STRONG = r"(?:stated|specified|mentioned|addressed|set\s+(?:out|forth)|indicated)"
_WEAK = r"(?:provided|given|included|defined|found|contained|identified|disclosed)"
_IN_DOC = (
    r"(?:in|by|within)\s+(?:the\s+)?(?:provided\s+|given\s+|available\s+|selected\s+)?"
    r"(?:agreement|contract|evidence|excerpts?|clauses?|text|documents?|[CU]\d{3})"
)
_ABSENCE = re.compile(
    "|".join(
        [
            rf"\b{_DOC}\s+(?:does|do|did)(?:\s+not|n't)\s+(?:\w+\s+)?"
            r"(?:state|specify|provide|mention|address|contain|include|set|say|indicate"
            r"|define|reference|cover|stipulate)\b",
            # "not specified." or "not specified in the agreement", but not "not specified in
            # Schedule A" or "in the Statement of Work" (contract content).
            rf"\bnot\s+(?:expressly\s+|explicitly\s+|clearly\s+)?{_STRONG}\b"
            rf"(?:\s+{_IN_DOC}|(?!\s+(?:in|by|within|under)\b))",
            rf"\bnot\s+(?:expressly\s+|explicitly\s+)?{_WEAK}\s+{_IN_DOC}",
            r"\b(?:is|are)\s+silent\b",
            r"\bthere\s+(?:is|are)\s+no\s+(?:express\s+|explicit\s+|specific\s+)?"
            r"(?:provision|mention|information|reference|statement|clause)s?\b",
            r"\bno\s+(?:information|mention)\b",
        ]
    ),
    re.IGNORECASE,
)
_SENTENCE = re.compile(r"(?<=[.!?])\s+")
# A redacted value is present but blacked out, not absent (G0.2a): "not disclosed in the
# agreement; it is redacted as [***]" reports a redaction.
REDACTION_MARKER = re.compile(r"redact|blacked[\s-]*out|\[\s*\*+\s*\]", re.IGNORECASE)
ANSWERING = ("answered", "partially_answered")


def absence_statements(text: str) -> list[str]:
    """Sentences of text that state something is absent from the contract or evidence."""
    return [s for s in _SENTENCE.split(text) if s and _ABSENCE.search(s)]


def _absence_failures(ans: Answer, contract_ids: Sequence[str]) -> list[str]:
    stated = absence_statements(ans.answer)
    for c in ans.claims:
        stated += absence_statements(c.text)
    if any(claim.citations for claim in ans.claims):
        # A cited sentence that says the value is redacted is a redaction, not absence.
        stated = [s for s in stated if not REDACTION_MARKER.search(s)]
    failures: list[str] = []
    if len(contract_ids) <= 1:
        if stated and ans.status in ANSWERING:
            failures.append(
                f"absence stated with status {ans.status}: {stated[0][:100]!r}. Absence may "
                "only be stated through status insufficient_evidence: either answer only what "
                "the evidence states and put the gap in missing_information, or abstain"
            )
        return failures
    if ans.status not in ANSWERING:
        return failures
    if stated and ans.status == "answered":
        failures.append(
            f"absence stated with status answered in a comparison: {stated[0][:100]!r}. Use "
            "partially_answered and name the contract that lacks evidence in "
            "missing_information"
        )
    named = {cid for s in stated for cid in contract_ids if cid in s}
    cited = {c.clause_id.split(":", 1)[0] for claim in ans.claims for c in claim.citations}
    uncited = [cid for cid in contract_ids if cid not in cited]
    if ans.status == "answered":
        named |= set(uncited)
    elif stated and not named:
        named = set(uncited)
    for cid in sorted(named):
        if cid not in ans.missing_information:
            failures.append(
                f"absence for {cid} not declared: {cid} has no supporting citation or is said "
                f"to lack the information, so the status must be partially_answered with {cid} "
                "named in missing_information"
            )
    return failures

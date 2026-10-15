"""Load and check gold questions: structure, manifest IDs, category targets and quotes.

Quotes are labelled from the PDF, so they are matched against the contract's extracted
text after normalising what PDF viewers and EDGAR conversions change: whitespace, curly
quotes, dashes, the U+037E semicolon lookalike, soft hyphens and hyphenated line breaks.
"""

from __future__ import annotations

import csv
import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from jsonschema import Draft202012Validator
from rapidfuzz import fuzz

from contract_intel.domain.models import Clause
from contract_intel.ingestion.extract import ExtractedText

TARGETS: dict[str, int] = {
    "exact": 20,
    "paraphrase": 20,
    "numeric": 15,
    "no_answer": 20,
    "multi_clause": 12,
    "clause_number": 8,
    "negation": 8,
    "comparison": 8,
    "portfolio": 9,
}
SPLIT_TARGETS = {"dev": 80, "test": 40}

_CHAR_MAP = {
    **dict.fromkeys(map(chr, (0x201C, 0x201D, 0x201E, 0x00AB, 0x00BB)), '"'),
    **dict.fromkeys(map(chr, (0x2018, 0x2019, 0x201A, 0x2032)), "'"),
    **dict.fromkeys(map(chr, (0x2013, 0x2014, 0x2212)), "-"),
    chr(0x037E): ";",
}
_SOFT_HYPHEN = chr(0x00AD)
_CONTEXT = 60

Level = Literal["error", "warning"]


@dataclass(frozen=True)
class Issue:
    level: Level
    question_id: str
    message: str


@dataclass(frozen=True)
class CategoryCount:
    category: str
    dev: int
    test: int
    total: int
    target: int


def _normalise_with_map(s: str) -> tuple[str, list[int]]:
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
    return _normalise_with_map(s)[0]


# loading


def _csv_records(path: Path) -> list[dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            qid = row["question_id"].strip()
            if qid not in records:
                rec: dict[str, Any] = {
                    "question_id": qid,
                    "question": row["question"].strip(),
                    "category": row["category"].strip(),
                    "split": row["split"].strip(),
                    "contract_ids": [
                        c for c in row["contract_ids"].replace(",", ";").split(";") if c.strip()
                    ],
                    "answer": row["answer"].strip() or None,
                    "evidence": [],
                }
                if (row.get("answer_type") or "").strip():
                    rec["answer_type"] = row["answer_type"].strip()
                requires = [x.strip() for x in (row.get("requires") or "").split(";") if x.strip()]
                if requires:
                    rec["requires"] = requires
                rec["contract_ids"] = [c.strip() for c in rec["contract_ids"]]
                near = (row.get("near_miss") or "").strip().lower()
                if near:
                    rec["near_miss"] = near in ("true", "yes", "1")
                for key in ("register_field", "notes"):
                    if (row.get(key) or "").strip():
                        rec[key] = row[key].strip()
                records[qid] = rec
            quote = (row.get("evidence_quote") or "").strip()
            if quote:
                ev: dict[str, Any] = {
                    "contract_id": row["evidence_contract_id"].strip(),
                    "page": int(row["evidence_page"]),
                    "quote": quote,
                }
                if (row.get("evidence_clause_number") or "").strip():
                    ev["clause_number"] = row["evidence_clause_number"].strip()
                kind = (row.get("evidence_kind") or "").strip().lower()
                if kind == "distractor":
                    records[qid].setdefault("distractor_evidence", []).append(ev)
                else:
                    records[qid]["evidence"].append(ev)
    return list(records.values())


def load_gold(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".csv":
        return _csv_records(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def _spans(rec: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Evidence and distractor rows, each tagged with its kind."""
    return [("evidence", e) for e in rec.get("evidence") or []] + [
        ("distractor", e) for e in rec.get("distractor_evidence") or []
    ]


# structure


def validate_records(
    records: list[dict[str, Any]], schema: dict[str, Any], manifest_ids: set[str]
) -> list[Issue]:
    validator = Draft202012Validator(schema)
    issues: list[Issue] = []
    seen: set[str] = set()
    for rec in records:
        qid = str(rec.get("question_id", "?"))
        if qid in seen:
            issues.append(Issue("error", qid, "duplicate question_id"))
        seen.add(qid)
        for err in sorted(validator.iter_errors(rec), key=lambda e: list(e.absolute_path)):
            where = "/".join(str(p) for p in err.absolute_path) or "record"
            issues.append(Issue("error", qid, f"{where}: {err.message}"))

        named = set(rec.get("contract_ids") or [])
        for cid in sorted(named - manifest_ids):
            issues.append(Issue("error", qid, f"contract_ids: {cid} is not in data/manifest.csv"))
        for kind, ev in _spans(rec):
            cid = ev.get("contract_id")
            if cid not in manifest_ids:
                issues.append(Issue("error", qid, f"{kind}: {cid} is not in data/manifest.csv"))
            elif named and cid not in named:
                issues.append(
                    Issue("error", qid, f"{kind}: {cid} is not one of the question's contract_ids")
                )
        if rec.get("near_miss") is True and not rec.get("distractor_evidence"):
            issues.append(Issue("warning", qid, "near-miss has no distractor_evidence"))
    return issues


def category_counts(records: list[dict[str, Any]]) -> list[CategoryCount]:
    rows = []
    for cat, target in TARGETS.items():
        dev = sum(1 for r in records if r.get("category") == cat and r.get("split") == "dev")
        test = sum(1 for r in records if r.get("category") == cat and r.get("split") == "test")
        rows.append(CategoryCount(cat, dev, test, dev + test, target))
    return rows


def check_split_rule(records: list[dict[str, Any]], holdouts: set[str]) -> list[Issue]:
    """Test questions use only hold-out contracts; dev questions use none.

    A question uses every contract it names and every contract its evidence or
    distractor evidence comes from. Portfolio questions name no contracts, so their
    evidence (one row per aggregated contract) is their scope and must not be empty.
    """
    issues: list[Issue] = []
    for rec in records:
        used: set[str] = set(rec.get("contract_ids") or [])
        used |= {str(e.get("contract_id")) for _, e in _spans(rec)}
        qid = str(rec.get("question_id", "?"))
        if rec.get("category") == "portfolio" and not rec.get("evidence"):
            issues.append(
                Issue("error", qid, "portfolio question has no evidence, so its scope is unchecked")
            )
        elif rec.get("split") == "test" and not used <= holdouts:
            issues.append(
                Issue("error", qid, f"test question uses non-holdout {sorted(used - holdouts)}")
            )
        elif rec.get("split") == "dev" and used & holdouts:
            issues.append(
                Issue("error", qid, f"dev question uses holdout {sorted(used & holdouts)}")
            )
    return issues


# quotes


def check_quotes(
    records: list[dict[str, Any]], text_for: Callable[[str], ExtractedText]
) -> list[Issue]:
    cache: dict[str, tuple[ExtractedText, str, list[int]]] = {}
    issues: list[Issue] = []
    for rec in records:
        qid = str(rec.get("question_id", "?"))
        for kind, ev in _spans(rec):
            label = "" if kind == "evidence" else "distractor "
            cid = ev["contract_id"]
            if cid not in cache:
                content = text_for(cid)
                cache[cid] = (content, *_normalise_with_map(content.text))
            content, norm, idx = cache[cid]
            quote = normalise_for_match(ev["quote"])
            pos = norm.find(quote)
            if pos < 0:
                lower = norm.lower().find(quote.lower())
                if lower >= 0:
                    page = content.page_for_offset(idx[lower])
                    issues.append(
                        Issue(
                            "warning",
                            qid,
                            f"{label}{cid} p{ev['page']}: quote matches only ignoring case"
                            f" (page {page})",
                        )
                    )
                    continue
                closest = _closest(cid, ev, quote, content, norm, idx)
                issues.append(Issue("error", qid, f"{label}{closest}"))
                continue
            page = content.page_for_offset(idx[pos])
            end_page = content.page_for_offset(idx[pos + len(quote) - 1])
            if ev["page"] not in (page, end_page):
                issues.append(
                    Issue(
                        "warning",
                        qid,
                        f"{label}{cid}: quote is on page {page}, labelled page {ev['page']}",
                    )
                )
    return issues


def _closest(
    cid: str, ev: dict[str, Any], quote: str, content: ExtractedText, norm: str, idx: list[int]
) -> str:
    match = fuzz.partial_ratio_alignment(quote, norm)
    if match is None:
        return f"{cid} p{ev['page']}: quote not found and no close match: {ev['quote'][:80]!r}"
    start, end = match.dest_start, match.dest_end
    while start > 0 and norm[start - 1] != " ":  # widen to whole words for readability
        start -= 1
    while end < len(norm) and norm[end] != " ":
        end += 1
    found = norm[start:end]
    page = content.page_for_offset(idx[start]) if start < len(idx) else "?"
    return (
        f"{cid} p{ev['page']}: quote not found: {quote[: _CONTEXT * 2]!r}; "
        f"closest match ({match.score:.0f}%) on page {page}: {found!r}"
    )


# clause numbers

_NUMBER_WORDS_RE = re.compile(r"\b(section|article|clause|paragraph|para|sec)\.?", re.IGNORECASE)


def _number_key(s: str) -> str:
    """'Section 14.2.' -> '14.2'; '6 (b)' and '6.b' -> '6.b'; 'VI(C)' and 'VI.C' -> 'vi.c'."""
    s = _NUMBER_WORDS_RE.sub("", s.lower())
    s = re.sub(r"[()\s]+", ".", s)
    return re.sub(r"\.+", ".", s).strip(".")


def _subtree_ends(clauses: list[Clause]) -> dict[str, int]:
    """Each clause's char end including its descendants (parents hold only their own text)."""
    ends = {c.clause_id: c.char_end for c in clauses}
    for c in sorted(clauses, key=lambda c: -c.level):
        if c.parent_id in ends:
            ends[c.parent_id] = max(ends[c.parent_id], ends[c.clause_id])
    return ends


def locate_clause(
    ev: dict[str, Any],
    text_for: Callable[[str], ExtractedText],
    clauses_for: Callable[[str], list[Clause]],
) -> tuple[bool, Clause | None]:
    """(quote found, deepest clause whose subtree holds the whole quote)."""
    span = quote_span(text_for(ev["contract_id"]).text, ev["quote"])
    if span is None:
        return False, None
    return True, clause_for_span(span, clauses_for(ev["contract_id"]))


def quote_span(text: str, quote: str) -> tuple[int, int] | None:
    """[start, end) of the first normalised match of `quote` in `text`, in raw offsets."""
    spans = quote_spans(text, quote, limit=1)
    return spans[0] if spans else None


def quote_spans(text: str, quote: str, limit: int | None = None) -> list[tuple[int, int]]:
    """Every normalised match of `quote` in `text` as raw [start, end) offsets."""
    norm, idx = _normalise_with_map(text)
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


def check_clause_numbers(
    records: list[dict[str, Any]],
    text_for: Callable[[str], ExtractedText],
    clauses_for: Callable[[str], list[Clause]],
) -> list[Issue]:
    """Flag evidence whose clause number differs from the parsed clause at the quote.

    The parsed clause is the deepest one whose subtree contains the whole matched quote, so
    a quote spanning (1)-(4) is compared with their parent, not with item (1).
    """
    issues: list[Issue] = []
    for rec in records:
        qid = str(rec.get("question_id", "?"))
        for kind, ev in _spans(rec):
            written = (ev.get("clause_number") or "").strip()
            if not written:
                continue
            found, clause = locate_clause(ev, text_for, clauses_for)
            if not found:
                continue  # reported by check_quotes
            label = "" if kind == "evidence" else "distractor "
            where = f"{label}{ev['contract_id']} p{ev['page']}"
            if clause is None:
                msg = f"{where}: no clause holds the quote; {written!r}"
                issues.append(Issue("warning", qid, msg))
                continue
            key = clause.clause_id.split(":", 1)[1]
            candidates = {
                _number_key(key),
                _number_key(key.split("/")[-1]),
                _number_key(clause.number or ""),
            }
            if _number_key(written) not in candidates:
                issues.append(
                    Issue(
                        "warning",
                        qid,
                        f"{where}: labelled {written!r}, parser has "
                        f"{clause.clause_id} (number {clause.number!r}, {clause.node_type})",
                    )
                )
    return issues


# mapping


def map_gold(
    records: list[dict[str, Any]],
    text_for: Callable[[str], ExtractedText],
    clauses_for: Callable[[str], list[Clause]],
) -> list[dict[str, Any]]:
    """Gold clause IDs per question, re-derived from the quotes on every parse.

    gold_clause_ids come from evidence only and are the retrieval and citation targets.
    distractor_clause_ids come from distractor_evidence, the trap clause of a near-miss.
    They are kept separate and never count as a hit; scoring uses them only to ask whether
    the trap was retrieved and whether the system still abstained.

    answer_type is carried through so scoring can filter: answered and redacted questions
    count for retrieval recall and citation scoring; only absent questions are used for
    abstention accuracy and threshold calibration.
    """
    out = []
    for rec in records:
        ids: dict[str, list[str]] = {"evidence": [], "distractor": []}
        unmapped = []
        for kind, ev in _spans(rec):
            _, clause = locate_clause(ev, text_for, clauses_for)
            if clause is None:
                unmapped.append(f"{kind}:{ev['contract_id']}:p{ev['page']}")
            elif clause.clause_id not in ids[kind]:
                ids[kind].append(clause.clause_id)
        out.append(
            {
                "question_id": rec.get("question_id"),
                "split": rec.get("split"),
                "category": rec.get("category"),
                "answer_type": rec.get("answer_type"),
                "gold_clause_ids": ids["evidence"],
                "distractor_clause_ids": [c for c in ids["distractor"] if c not in ids["evidence"]],
                "unmapped": unmapped,
            }
        )
    return out

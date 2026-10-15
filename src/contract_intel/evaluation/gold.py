"""Load and check gold questions: structure, manifest IDs, category targets and quotes.

Quotes are labelled from the PDF, so they are matched against the contract's extracted
text after normalising what PDF viewers and EDGAR conversions change: whitespace, curly
quotes, dashes, the U+037E semicolon lookalike, soft hyphens and hyphenated line breaks.
"""

from __future__ import annotations

import csv
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from jsonschema import Draft202012Validator
from rapidfuzz import fuzz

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
                records[qid]["evidence"].append(ev)
    return list(records.values())


def load_gold(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".csv":
        return _csv_records(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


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
        for ev in rec.get("evidence") or []:
            cid = ev.get("contract_id")
            if cid not in manifest_ids:
                issues.append(Issue("error", qid, f"evidence: {cid} is not in data/manifest.csv"))
            elif named and cid not in named:
                issues.append(
                    Issue(
                        "error", qid, f"evidence: {cid} is not one of the question's contract_ids"
                    )
                )
    return issues


def category_counts(records: list[dict[str, Any]]) -> list[CategoryCount]:
    rows = []
    for cat, target in TARGETS.items():
        dev = sum(1 for r in records if r.get("category") == cat and r.get("split") == "dev")
        test = sum(1 for r in records if r.get("category") == cat and r.get("split") == "test")
        rows.append(CategoryCount(cat, dev, test, dev + test, target))
    return rows


# quotes


def check_quotes(
    records: list[dict[str, Any]], text_for: Callable[[str], ExtractedText]
) -> list[Issue]:
    cache: dict[str, tuple[ExtractedText, str, list[int]]] = {}
    issues: list[Issue] = []
    for rec in records:
        qid = str(rec.get("question_id", "?"))
        for ev in rec.get("evidence") or []:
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
                            f"{cid} p{ev['page']}: quote matches only ignoring case (page {page})",
                        )
                    )
                    continue
                issues.append(Issue("error", qid, _closest(cid, ev, quote, content, norm, idx)))
                continue
            page = content.page_for_offset(idx[pos])
            end_page = content.page_for_offset(idx[pos + len(quote) - 1])
            if ev["page"] not in (page, end_page):
                issues.append(
                    Issue(
                        "warning",
                        qid,
                        f"{cid}: quote is on page {page}, labelled page {ev['page']}",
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

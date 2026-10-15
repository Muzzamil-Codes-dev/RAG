"""Silver questions from CUAD's own annotations, for harness sanity checks only.

One template question per CUAD category that matches a register field, for the dev
contracts only. CUAD answer spans are located in our extracted text; when a span occurs
more than once, the occurrence whose relative position best matches CUAD's answer_start
is used. Silver results are never a headline metric.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from contract_intel.domain.models import Clause
from contract_intel.evaluation.gold import clause_for_span, quote_spans
from contract_intel.ingestion.extract import ExtractedText

# CUAD category -> (register field, template question)
CATEGORIES: dict[str, tuple[str, str]] = {
    "Effective Date": ("effective_date", "From what date is this agreement effective?"),
    "Expiration Date": ("expiry", "When does the agreement's term end?"),
    "Renewal Term": (
        "renewal_type",
        "Does the agreement renew after its initial term, and for how long?",
    ),
    "Notice Period To Terminate Renewal": (
        "termination_notice",
        "How much notice is needed to stop the agreement from renewing?",
    ),
    "Governing Law": ("governing_law", "Which jurisdiction's law governs this agreement?"),
    "Cap On Liability": (
        "liability_cap",
        "Is either party's liability capped, and at what amount?",
    ),
    "Termination For Convenience": (
        "termination_notice",
        "Can a party end the agreement without cause, and on what notice?",
    ),
}
MIN_SPAN_CHARS = 3


def locate_answer(
    text: str, answer: str, answer_start: int, context_len: int
) -> tuple[int, int] | None:
    """Our [start, end) for a CUAD answer, choosing the occurrence nearest its relative position."""
    spans = quote_spans(text, answer)
    if not spans:
        return None
    target = answer_start / max(context_len, 1)
    return min(spans, key=lambda s: abs(s[0] / max(len(text), 1) - target))


def build_silver(
    cuad_docs: Iterable[dict[str, Any]],
    contract_for_title: dict[str, str],
    corpus: Callable[[str], tuple[ExtractedText, list[Clause]]],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Silver records plus span-mapping counts."""
    records: list[dict[str, Any]] = []
    stats = {"spans": 0, "mapped": 0, "too_short": 0, "not_found": 0, "no_clause": 0}
    for doc in cuad_docs:
        cid = contract_for_title.get(doc["title"])
        if cid is None:
            continue
        content, clauses = corpus(cid)
        para = doc["paragraphs"][0]
        for qa in para["qas"]:
            cuad_cat = qa["id"].split("__")[-1]
            if cuad_cat not in CATEGORIES or not qa["answers"]:
                continue
            field, question = CATEGORIES[cuad_cat]
            evidence, clause_ids = [], []
            for ans in qa["answers"]:
                stats["spans"] += 1
                if len(ans["text"].strip()) < MIN_SPAN_CHARS:
                    stats["too_short"] += 1
                    continue
                span = locate_answer(
                    content.text, ans["text"], ans["answer_start"], len(para["context"])
                )
                if span is None:
                    stats["not_found"] += 1
                    continue
                clause = clause_for_span(span, clauses)
                if clause is None:
                    stats["no_clause"] += 1
                    continue
                stats["mapped"] += 1
                evidence.append(
                    {
                        "contract_id": cid,
                        "page": content.page_for_offset(span[0]),
                        "quote": content.text[span[0] : span[1]],
                        "char_start": span[0],
                        "char_end": span[1],
                    }
                )
                if clause.clause_id not in clause_ids:
                    clause_ids.append(clause.clause_id)
            if not evidence:
                continue
            records.append(
                {
                    "question_id": "",
                    "source": "silver",
                    "split": "dev",
                    "category": "silver_" + cuad_cat.lower().replace(" ", "_"),
                    "cuad_category": cuad_cat,
                    "register_field": field,
                    "question": question,
                    "contract_ids": [cid],
                    "answer_type": "answered",
                    "evidence": evidence,
                    "gold_clause_ids": clause_ids,
                }
            )
    records.sort(key=lambda r: (r["contract_ids"][0], r["cuad_category"]))
    for i, r in enumerate(records, 1):
        r["question_id"] = f"S{i:03d}"
    return records, stats

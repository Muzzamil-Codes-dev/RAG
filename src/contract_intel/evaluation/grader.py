"""LLM grader for answer correctness against the gold answer (not trusted until it agrees
with Ras's hand grades on a sample; see reports/G0.2_human_grading.csv)."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from contract_intel.providers.base import LLMProvider, Usage

GRADER_PROMPT = Path(__file__).resolve().parents[1] / "generation" / "prompts" / "grader_v1.md"
GRADES = ("correct", "partially_correct", "incorrect")
GRADE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "grade": {"type": "string", "enum": list(GRADES)},
        "reason": {"type": "string"},
    },
    "required": ["grade", "reason"],
    "additionalProperties": False,
}
NO_ANSWER = "(no answer: the contract does not contain this information)"


def render_grading(question: str, gold_answer: str | None, final: Mapping[str, Any]) -> str:
    claims = "\n".join(f"- {c['text']}" for c in final.get("claims", [])) or "(none)"
    return (
        f"<question>{question}</question>\n"
        f"<gold_answer>{gold_answer or NO_ANSWER}</gold_answer>\n"
        f'<system_answer status="{final.get("status")}">\n{final.get("answer") or "(empty)"}\n'
        f"Claims:\n{claims}\n</system_answer>"
    )


def grade(
    provider: LLMProvider, question: str, gold_answer: str | None, final: Mapping[str, Any]
) -> tuple[dict[str, Any], Usage]:
    system = GRADER_PROMPT.read_text(encoding="utf-8")
    result = provider.generate_structured(
        system, render_grading(question, gold_answer, final), GRADE_SCHEMA, max_tokens=4000
    )
    data = result.data or {"grade": "ungraded", "reason": f"no JSON ({result.usage.stop_reason})"}
    return data, result.usage

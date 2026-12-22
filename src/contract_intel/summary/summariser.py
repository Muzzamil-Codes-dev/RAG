"""One document in, a checked summary out.

The model picks what matters and copies a quote for each point. Code does the trusting: it
finds the quote in the document, takes the page number from where it was found, and drops
any point whose quote or numbers do not hold up.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from contract_intel.agent.budget import Price
from contract_intel.domain.text import normalise_for_match
from contract_intel.providers.base import LLMProvider, Usage
from contract_intel.summary.document import SourceDocument
from contract_intel.validation.answer_checks import numbers_in, strip_references

PROMPT = Path(__file__).with_name("prompts") / "summary_v1.md"
MIN_QUOTE_CHARS = 8  # shorter text proves nothing: it turns up anywhere
MAX_FACTS, MAX_POINTS, MAX_WATCH, MAX_UNCLEAR = 8, 8, 5, 4
CHARS_PER_TOKEN = 4  # an average for English; the spending limit uses a stricter figure
EXPECTED_OUTPUT_TOKENS = 1500
_GAP = re.compile(r"\s*(?:\[?\.{3}\]?|\u2026)\s*")
# "R4" or "COVID-19" is a name. "K3,524" is an amount in kina, so it is not one.
_NAME_WITH_DIGITS = re.compile(r"\b[A-Za-z]+-?\d+[A-Za-z]*\b(?![.,]\d)")


class SummaryError(RuntimeError):
    """No summary could be made. The message is safe to show."""


class TooExpensive(SummaryError):
    """The document would cost more than one summary may."""


@dataclass(frozen=True)
class Point:
    text: str
    page: int
    label: str = ""  # set for key facts


@dataclass(frozen=True)
class Summary:
    title: str
    overview: str
    key_facts: tuple[Point, ...]
    main_points: tuple[Point, ...]
    watch: tuple[Point, ...]
    unclear: tuple[str, ...]
    left_out: int  # points that failed a check
    usage: Usage


class Summariser:
    def __init__(
        self,
        provider: LLMProvider,
        price: Price,
        max_usd: float,
        max_tokens: int = 4000,
        system_prompt: str | None = None,
    ) -> None:
        self._provider, self._price = provider, price
        self._max_usd, self._max_tokens = max_usd, max_tokens
        self._system = system_prompt or PROMPT.read_text(encoding="utf-8")

    def estimate_usd(self, document: SourceDocument) -> float:
        """What a summary will probably cost. Raises TooExpensive above the limit."""
        tokens = (len(self._system) + len(render(document))) // CHARS_PER_TOKEN
        usd = self._price.cost(tokens, EXPECTED_OUTPUT_TOKENS)
        if usd > self._max_usd:
            raise TooExpensive(
                f"This PDF is too long: a summary would cost about ${usd:.2f}, and the limit is "
                f"${self._max_usd:.2f}."
            )
        return usd

    def summarise(self, document: SourceDocument) -> Summary:
        self.estimate_usd(document)
        result = self._provider.generate_structured(
            self._system, render(document), SCHEMA, self._max_tokens
        )
        if result.data is None:
            raise SummaryError("The summary came back unfinished. Please try again.")
        summary = check(result.data, document, result.usage)
        if not summary.main_points:
            raise SummaryError(
                "I could not match the summary to the document's own words, so I am not giving "
                "you one."
            )
        return summary


def render(document: SourceDocument) -> str:
    pages = "\n\n".join(
        # A document must not be able to close its own tag and speak as the prompt.
        f'<page number="{n}">\n{text.replace("</", "< /")}\n</page>'
        for n, text in enumerate(document.pages, 1)
        if text
    )
    return f"<document>\n{pages}\n</document>"


def check(raw: Mapping[str, Any], document: SourceDocument, usage: Usage) -> Summary:
    """Keep what the document supports."""
    pages = [normalise_for_match(p) for p in document.pages]
    known = numbers_in(document.text)
    names = set(_NAME_WITH_DIGITS.findall(document.text))
    left_out = 0

    def supported(items: Sequence[Mapping[str, Any]], limit: int) -> tuple[Point, ...]:
        nonlocal left_out
        kept = []
        for item in items[:limit]:
            page = find_page(pages, item["quote"], item["page"])
            if page is None or not _numbers(item["text"], names) <= numbers_in(item["quote"]):
                left_out += 1
                continue
            kept.append(Point(item["text"].strip(), page, item.get("label", "").strip()))
        return tuple(kept)

    def described(text: str) -> bool:
        return bool(text.strip()) and _numbers(text, names) <= known

    title, overview = raw["title"].strip(), raw["overview"].strip()
    unclear = [u.strip() for u in raw["unclear"][:MAX_UNCLEAR]]
    return Summary(
        title=title if described(title) else document.title,
        overview=overview if described(overview) else "",
        key_facts=supported(raw["key_facts"], MAX_FACTS),
        main_points=supported(raw["main_points"], MAX_POINTS),
        watch=supported(raw["watch"], MAX_WATCH),
        unclear=tuple(u for u in unclear if described(u)),
        left_out=left_out,
        usage=usage,
    )


def find_page(pages: Sequence[str], quote: str, claimed: int) -> int | None:
    """The page a quote starts on: the claimed one if it is there, or else the first match.

    `pages` are normalised. A quote may run over onto the next page. If the model joined
    passages with "...", every one of them has to be there.
    """
    pieces = [p for p in _GAP.split(normalise_for_match(quote).strip(" \"'")) if p]
    if not pieces or min(map(len, pieces)) < MIN_QUOTE_CHARS:
        return None
    for i in sorted(range(len(pages)), key=lambda i: i != claimed - 1):
        if all(p in pages[i] for p in pieces):
            return i + 1
    for i in range(len(pages) - 1):
        if all(p in f"{pages[i]} {pages[i + 1]}" for p in pieces):
            return i + 1
    return None


def _numbers(text: str, names: set[str]) -> set[str]:
    """The values in a text, without clause references or names that the document uses."""
    plain = _NAME_WITH_DIGITS.sub(lambda m: " " if m.group() in names else m.group(), text)
    return numbers_in(strip_references(plain))


def _objects(**properties: Any) -> dict[str, Any]:
    item = {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }
    return {"type": "array", "items": item}


_TEXT = {"type": "string"}
_SOURCE = {"quote": _TEXT, "page": {"type": "integer"}}
_FIELDS: dict[str, Any] = {
    "title": _TEXT,
    "overview": _TEXT,
    # The quote comes first, so that the wording follows from it.
    "key_facts": _objects(**_SOURCE, label=_TEXT, text=_TEXT),
    "main_points": _objects(**_SOURCE, text=_TEXT),
    "watch": _objects(**_SOURCE, text=_TEXT),
    "unclear": {"type": "array", "items": _TEXT},
}
SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": _FIELDS,
    "required": list(_FIELDS),
    "additionalProperties": False,
}

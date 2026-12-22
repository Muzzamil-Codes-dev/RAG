"""Contract pages as images, and where a quote sits on them."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import pymupdf

MAX_SCALE = 3.0
_WINDOW = 8  # words per piece when a quote does not match as a whole


@dataclass(frozen=True)
class Highlight:
    """Rectangles as fractions of the page, so they fit an image of any size."""

    page: int
    rects: list[tuple[float, float, float, float]]


def render_page(pdf: Path, page: int, scale: float = 1.6) -> bytes:
    """One page as PNG. Pages count from 1, as in the clause records."""
    with pymupdf.open(pdf) as doc:
        if not 1 <= page <= doc.page_count:
            raise IndexError(f"page {page} is outside 1 to {doc.page_count}")
        zoom = pymupdf.Matrix(min(scale, MAX_SCALE), min(scale, MAX_SCALE))
        return bytes(doc[page - 1].get_pixmap(matrix=zoom, alpha=False).tobytes("png"))


def locate_quote(pdf: Path, quote: str, pages: Iterable[int]) -> list[Highlight]:
    """Where the quote appears on the given pages. Empty when it cannot be found.

    The parser joins lines and repairs hyphens, so a quote may not match the page as one
    string. It is then searched for in short overlapping runs of words.
    """
    words = quote.split()
    if not words:
        return []
    with pymupdf.open(pdf) as doc:
        wanted = [p for p in pages if 1 <= p <= doc.page_count]
        whole = _search(doc, [" ".join(words)], wanted)
        if whole or len(words) <= _WINDOW:
            return whole
        step = _WINDOW // 2
        pieces = [" ".join(words[i : i + _WINDOW]) for i in range(0, len(words) - step, step)]
        return _search(doc, pieces, wanted)


def _search(doc: pymupdf.Document, needles: list[str], pages: list[int]) -> list[Highlight]:
    found = []
    for number in pages:
        page = doc[number - 1]
        width, height = page.rect.width, page.rect.height
        rects = [
            (
                round(r.x0 / width, 4),
                round(r.y0 / height, 4),
                round(r.x1 / width, 4),
                round(r.y1 / height, 4),
            )
            for needle in needles
            for r in page.search_for(needle)
        ]
        if rects:
            found.append(Highlight(number, list(dict.fromkeys(rects))))
    return found

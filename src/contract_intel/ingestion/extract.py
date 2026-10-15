"""PDF text extraction with PyMuPDF.

Produces one normalised full text per contract plus the visual lines it was built from,
each with page, bbox, font size, bold flag and char offsets into the full text.
Running headers/footers and page numbers are removed; words split across lines by a
hyphen are rejoined when the whole word occurs elsewhere in the document.
"""

from __future__ import annotations

import bisect
import itertools
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from pathlib import Path

import pymupdf

# Characters EDGAR PDFs use in place of plain ones.
_CHAR_MAP = str.maketrans({"\xa0": " ", "\u037e": ";", "\u2009": " ", "\u202f": " "})
_SOFT_HYPHEN = "\xad"
_INTERNAL_GAP_RE = re.compile(r"\S {3,}(?=\S)")

_PAGE_OF_RE = re.compile(r"^page\s+\d+(\s+of\s+\d+)?$", re.IGNORECASE)
_DASHED_NUMBER_RE = re.compile("^[-\u2013\u2014]\\s*\\d{1,3}\\s*[-\u2013\u2014]$")
_BARE_NUMBER_RE = re.compile(r"^\d{1,3}$")
_PREFIXED_NUMBER_RE = re.compile(r"^[A-Z]{1,2}\s*-\s*\d{1,3}$")  # exhibit pages: "E - 12"

_EDGE_LINES = 3  # lines from the top/bottom of a page that can be running headers/footers
_MIN_RUNNING_LETTERS = 4
_FRAGMENT_Y_TOLERANCE = 2.5
_COLUMN_GAP_PT = 30.0
_TOUCHING_PT = 1.0  # fragments this close are one word ("16" + "th")
_LEADING_LABEL_RE = re.compile(
    r"^(?:\d{1,3}|\(?[0-9A-Za-z]{1,6}(?:(?:\.[0-9A-Za-z]{1,3})+[.)]?|[.)]))$"
)  # "2", "II.", "(viii)", "3.2.", "2.1"
_SUPERSCRIPT_RATIO = 0.8
_PROSE_WORDS = 6  # text after a bare number this long is a clause, not a cell
_RARE_RUNNING_PAGES = 3  # an edge-only line on this many pages is running even if rare
_TABLE_MIN_LINES = 3


@dataclass(frozen=True)
class Line:
    page: int
    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    size: float = 10.0
    bold: bool = False
    indent: int = 0
    col_gaps: int = 0
    table: int | None = None  # id of the table region this row belongs to
    cells: tuple[str, ...] = ()  # text split at column gaps


@dataclass(frozen=True)
class PageInfo:
    number: int
    width: float
    height: float


@dataclass(frozen=True)
class PlacedLine:
    line: Line
    char_start: int
    char_end: int


@dataclass(frozen=True)
class RemovedLine:
    line: Line
    reason: str  # "page_number" | "running"


@dataclass
class ExtractedText:
    text: str
    lines: list[PlacedLine]
    page_count: int
    _starts: list[int] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._starts = [pl.char_start for pl in self.lines]

    def page_for_offset(self, offset: int) -> int:
        i = bisect.bisect_right(self._starts, offset) - 1
        return self.lines[max(i, 0)].line.page


@dataclass
class ExtractedDocument:
    source: Path
    pages: list[PageInfo]
    content: ExtractedText
    removed: list[RemovedLine]
    table_pages: list[int]

    @property
    def text(self) -> str:
        return self.content.text


def normalise_line_text(raw: str) -> tuple[str, int]:
    """Map EDGAR lookalike characters, collapse whitespace; return text and indent."""
    s = raw.translate(_CHAR_MAP).replace(_SOFT_HYPHEN, "")
    indent = len(s) - len(s.lstrip())
    return " ".join(s.split()), indent


def _leading_label(first: str, following: str) -> bool:
    """A numbering label set apart from its text: "II.    TERM", "6.4   On the...".

    A bare number only counts when prose follows; "4   Below" is a numeric table column.
    """
    if not _LEADING_LABEL_RE.match(first.strip()):
        return False
    return not first.strip().isdigit() or len(following.split()) >= _PROSE_WORDS


def count_internal_gaps(raw: str) -> int:
    """Runs of 3+ spaces between words, as fixed-width text uses for table columns.

    Padding straight after a short leading label ("II.    TERM", "1.    You") is
    fixed-width numbering layout, not a column.
    """
    s = raw.translate(_CHAR_MAP).strip()
    gaps = list(_INTERNAL_GAP_RE.finditer(s))
    if gaps and _leading_label(s[: gaps[0].start() + 1], s[gaps[0].end() :].split("   ")[0]):
        gaps = gaps[1:]
    return len(gaps)


def cells_of(raw: str) -> tuple[str, ...]:
    """Fixed-width text split at runs of 3+ spaces, keeping "II.    TERM" together."""
    pieces = [p for p in re.split(r" {3,}", raw.translate(_CHAR_MAP).strip()) if p.strip()]
    if len(pieces) > 1 and _leading_label(pieces[0], pieces[1]):
        pieces = [f"{pieces[0]} {pieces[1]}", *pieces[2:]]
    return tuple(normalise_line_text(p)[0] for p in pieces)


def merge_visual_lines(fragments: list[Line]) -> list[Line]:
    """Join fragments that share a baseline (e.g. "3.2." and "SERVERS:") into one line."""
    ordered = sorted(fragments, key=lambda f: (f.page, f.y0, f.x0))
    groups: list[list[Line]] = []
    for frag in ordered:
        last = groups[-1] if groups else None
        if (
            last
            and last[0].page == frag.page
            and abs(last[0].y0 - frag.y0) <= _FRAGMENT_Y_TOLERANCE
        ):
            last.append(frag)
        else:
            groups.append([frag])
    groups = _attach_superscripts(groups)

    merged = []
    for group in groups:
        group.sort(key=lambda f: f.x0)
        x_gaps = sum(1 for a, b in itertools.pairwise(group) if b.x0 - a.x1 > _COLUMN_GAP_PT)
        label_first = len(group) > 1 and _leading_label(group[0].text, group[1].text)
        if label_first and group[1].x0 - group[0].x1 > _COLUMN_GAP_PT:
            x_gaps -= 1  # "6.4" set apart from its clause text is numbering, not a column
        longest = max(group, key=lambda f: len(f.text))
        text = group[0].text
        for a, b in itertools.pairwise(group):
            text += ("" if b.x0 - a.x1 < _TOUCHING_PT else " ") + b.text
        cells: list[str] = list(group[0].cells or (group[0].text,))
        for a, b in itertools.pairwise(group):
            more = list(b.cells or (b.text,))
            gap = b.x0 - a.x1
            if gap > _COLUMN_GAP_PT and not (label_first and a is group[0]):
                cells.extend(more)
            else:
                cells[-1] += ("" if gap < _TOUCHING_PT else " ") + more[0]
                cells.extend(more[1:])
        merged.append(
            Line(
                page=group[0].page,
                x0=group[0].x0,
                y0=min(f.y0 for f in group),
                x1=max(f.x1 for f in group),
                y1=max(f.y1 for f in group),
                text=text,
                size=longest.size,
                bold=all(f.bold for f in group),
                indent=group[0].indent,
                col_gaps=x_gaps + sum(f.col_gaps for f in group),
                cells=tuple(cells),
            )
        )
    return merged


def _smaller(a: list[Line], b: list[Line]) -> bool:
    return max(f.size for f in a) <= _SUPERSCRIPT_RATIO * max(f.size for f in b)


def _overlap(a: list[Line], b: list[Line]) -> bool:
    return min(f.y0 for f in a) < max(f.y1 for f in b) and max(f.y1 for f in a) > min(
        f.y0 for f in b
    )


def _attach_superscripts(groups: list[list[Line]]) -> list[list[Line]]:
    """Fold a small-font group ("th" in 16th) into the neighbouring line it overlaps."""
    out: list[list[Line]] = []
    for group in groups:
        prev = out[-1] if out else None
        if (
            prev is not None
            and prev[0].page == group[0].page
            and _overlap(prev, group)
            and (_smaller(group, prev) or _smaller(prev, group))
        ):
            prev.extend(group)
            continue
        out.append(group)
    return out


def is_page_number(line: Line, page: PageInfo) -> bool:
    text = line.text.strip()
    if any(r.match(text) for r in (_PAGE_OF_RE, _DASHED_NUMBER_RE, _PREFIXED_NUMBER_RE)):
        return True
    if not _BARE_NUMBER_RE.match(text):
        return False
    centre = (line.x0 + line.x1) / 2
    centred = abs(centre - page.width / 2) < page.width * 0.15
    in_edge = line.y0 < page.height * 0.08 or line.y1 > page.height * 0.92
    return centred or in_edge or line.indent >= 20


def _running_key(text: str) -> str:
    return " ".join(re.sub(r"\d+", "#", text.lower()).split())


def find_running_lines(lines: list[Line], page_count: int) -> set[int]:
    """Indices of lines recurring near the top or bottom of many pages."""
    by_page: dict[int, list[int]] = defaultdict(list)
    for i, ln in enumerate(lines):
        by_page[ln.page].append(i)

    seen: dict[tuple[str, str], set[int]] = defaultdict(set)
    candidates: dict[tuple[str, str], list[int]] = defaultdict(list)
    for page, idxs in by_page.items():
        for zone, picked in (("top", idxs[:_EDGE_LINES]), ("bottom", idxs[-_EDGE_LINES:])):
            for i in picked:
                key = (zone, _running_key(lines[i].text))
                seen[key].add(page)
                candidates[key].append(i)

    everywhere = Counter(_running_key(ln.text) for ln in lines)
    threshold = max(2, math.ceil(0.3 * page_count))
    flagged: set[int] = set()
    for key, pages in seen.items():
        letters = sum(c.isalpha() for c in key[1])
        if letters < _MIN_RUNNING_LETTERS:
            continue
        # Frequent at page edges, or rarer but never seen anywhere except page edges
        # (e.g. a confidentiality legend only on pages that carry redactions).
        edge_only = len(candidates[key]) == everywhere[key[1]]
        if len(pages) >= threshold or (edge_only and len(pages) >= _RARE_RUNNING_PAGES):
            flagged.update(candidates[key])
    return flagged


def word_vocabulary(lines: list[Line]) -> set[str]:
    return {w.strip(".,;:()\"'").lower() for ln in lines for w in ln.text.split()}


def dehyphenate(lines: list[Line], vocab: set[str]) -> list[Line]:
    """Rejoin "agree-" / "ment" when "agreement" occurs in the document; keep real hyphens."""
    out = list(lines)
    i = 0
    while i < len(out) - 1:
        cur, nxt = out[i], out[i + 1]
        if (
            cur.table is None
            and nxt.table is None
            and re.search(r"[a-z]-$", cur.text)
            and nxt.text[:1].islower()
        ):
            head, _, rest = nxt.text.partition(" ")
            prefix = cur.text.rsplit(" ", 1)[-1][:-1]
            bare = head.rstrip(".,;:)")
            joined = (prefix + bare).lower()
            hyphenated = f"{prefix}-{bare}".lower()
            if joined in vocab and hyphenated not in vocab:
                new_text = cur.text[:-1] + head
            else:
                new_text = cur.text + head
            out[i] = replace(cur, text=new_text)
            if rest:
                out[i + 1] = replace(nxt, text=rest)
            else:
                del out[i + 1]
                continue
        i += 1
    return out


def likely_table_pages(lines: list[Line]) -> list[int]:
    counts: dict[int, int] = defaultdict(int)
    for ln in lines:
        if ln.col_gaps >= 2:
            counts[ln.page] += 1
    return sorted(p for p, n in counts.items() if n >= _TABLE_MIN_LINES)


def build_text(lines: list[Line], page_count: int) -> ExtractedText:
    placed = []
    offset = 0
    for ln in lines:
        placed.append(PlacedLine(ln, offset, offset + len(ln.text)))
        offset += len(ln.text) + 1
    return ExtractedText("\n".join(ln.text for ln in lines), placed, page_count)


def _is_bold(span: dict[str, object]) -> bool:
    flags = int(span["flags"])  # type: ignore[call-overload]
    return bool(flags & 16) or "bold" in str(span["font"]).lower()


def _read_fragments(doc: pymupdf.Document) -> tuple[list[Line], list[PageInfo]]:
    fragments: list[Line] = []
    pages: list[PageInfo] = []
    for pno, page in enumerate(doc, start=1):
        pages.append(PageInfo(pno, page.rect.width, page.rect.height))
        for block in page.get_text("dict")["blocks"]:
            for pline in block.get("lines", []):
                spans = [s for s in pline["spans"] if s["text"].strip(" \xa0")]
                if not spans:
                    continue
                raw = "".join(s["text"] for s in pline["spans"])
                text, indent = normalise_line_text(raw)
                if not text:
                    continue
                size = max(spans, key=lambda s: len(s["text"]))["size"]
                x0, y0, x1, y1 = pline["bbox"]
                fragments.append(
                    Line(
                        page=pno,
                        x0=x0,
                        y0=y0,
                        x1=x1,
                        y1=y1,
                        text=text,
                        size=round(float(size), 1),
                        bold=all(_is_bold(s) for s in spans),
                        indent=indent,
                        col_gaps=count_internal_gaps(raw),
                        cells=cells_of(raw),
                    )
                )
    return fragments, pages


def extract_pdf(path: Path) -> ExtractedDocument:
    from contract_intel.ingestion.tables import apply_tables  # tables imports Line from here

    with pymupdf.open(path) as doc:
        fragments, pages = _read_fragments(doc)
        lines = merge_visual_lines(fragments)
        body, removed = _remove_page_furniture(lines, pages)
        body = apply_tables(body, doc)

    tables = sorted({ln.page for ln in body if ln.table is not None})
    body = dehyphenate(body, word_vocabulary(body))
    return ExtractedDocument(
        source=path,
        pages=pages,
        content=build_text(body, len(pages)),
        removed=removed,
        table_pages=tables,
    )


def _remove_page_furniture(
    lines: list[Line], pages: list[PageInfo]
) -> tuple[list[Line], list[RemovedLine]]:
    page_info = {p.number: p for p in pages}

    removed: list[RemovedLine] = []
    kept: list[Line] = []
    for ln in lines:
        if is_page_number(ln, page_info[ln.page]):
            removed.append(RemovedLine(ln, "page_number"))
        else:
            kept.append(ln)

    running = find_running_lines(kept, page_count=len(pages))
    removed += [RemovedLine(kept[i], "running") for i in sorted(running)]
    return [ln for i, ln in enumerate(kept) if i not in running], removed

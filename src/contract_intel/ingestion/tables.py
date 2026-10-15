"""Table regions: detect them, read cells with PyMuPDF, render rows as text lines.

PyMuPDF's find_tables() with the text strategy reads every justified prose page as a
many-column table, and its default ruling-line strategy misses EDGAR tables that have no
ruling lines. So regions are found first from the column-gap signal computed during
extraction (lines with gaps over 30pt or runs of 3+ spaces), and find_tables() is run
only inside those regions to recover the cell structure.
"""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Any

from contract_intel.ingestion.clause_tree import is_exhibit_label
from contract_intel.ingestion.extract import Line, normalise_line_text

_MIN_GAPPED_ROWS = 3
_MAX_PLAIN_RUN = 2  # section-header rows ("Escheatment Services") inside a table
_CLIP_MARGIN = 2.0
_SUB_ITEM_INDENT = 10.0
_MAX_ROW_NUMBER_DIGITS = 2
_DIGIT_RE = re.compile(r"\d")
_MIN_HEADER_CELLS = 3
_HEADER_SHARE = 0.6


def find_table_regions(lines: list[Line]) -> list[list[int]]:
    """Index runs, per page, of lines that look like table rows."""
    regions: list[list[int]] = []
    i, n = 0, len(lines)
    while i < n:
        if lines[i].col_gaps < 1 or is_exhibit_label(lines[i].text):
            i += 1
            continue
        run = [i]
        j = i + 1
        while j < n and lines[j].page == lines[i].page and not is_exhibit_label(lines[j].text):
            if lines[j].col_gaps >= 1 or _continues_row_numbers(lines[run[-1]], lines[j]):
                run.append(j)
                j += 1
                continue
            # Tolerate a plain run only if gapped rows resume right after it: up to two
            # section rows, or any number of sub-items indented under the table's rows.
            left = min(lines[r].x0 for r in run)
            k = j
            while (
                k < n
                and lines[k].page == lines[i].page
                and lines[k].col_gaps < 1
                and (k - j < _MAX_PLAIN_RUN or lines[k].x0 >= left + _SUB_ITEM_INDENT)
            ):
                k += 1
            plain = range(j, k)
            if len(plain) > _MAX_PLAIN_RUN and any(
                lines[p].x0 < left + _SUB_ITEM_INDENT for p in plain
            ):
                break
            if k < n and lines[k].page == lines[i].page and lines[k].col_gaps >= 1:
                run.extend(range(j, k))
                j = k
                continue
            break
        if sum(1 for r in run if lines[r].col_gaps >= 1) >= _MIN_GAPPED_ROWS:
            regions.append(run)
        i = run[-1] + 1
    return regions


def _row_number(ln: Line) -> int | None:
    head = ln.text.split(" ", 1)[0]
    return int(head) if head.isdigit() and len(head) <= _MAX_ROW_NUMBER_DIGITS else None


def _continues_row_numbers(prev: Line, cur: Line) -> bool:
    """'3 Next business day' after '2 3 hours': numbered table rows, not a new section."""
    a, b = _row_number(prev), _row_number(cur)
    return a is not None and b == a + 1


def _clean(cell: Any) -> str:
    return normalise_line_text(str(cell or ""))[0]


def render_rows(header: list[str] | None, rows: list[list[Any]]) -> list[str]:
    """One text line per row: 'header: value | header: value', empty cells skipped."""
    names = [_clean(h) for h in header] if header else []
    out = []
    for row in rows:
        parts = []
        for k, cell in enumerate(row):
            value = _clean(cell)
            if not value:
                continue
            name = names[k] if k < len(names) else ""
            parts.append(f"{name}: {value}" if name else value)
        if parts:
            out.append(" | ".join(parts))
    return out


def _header(rows: list[list[str]]) -> list[str] | None:
    """The first row is a header only if it clearly is one.

    3+ cells, no figures, no cell ending ":" ("Issues Covered:"), and at least 60% of the
    multi-cell rows below share its width. Two-column tables are left unnamed: their top
    row is usually a section label ("Annual Compliance Services | Included").
    """
    if not rows or len(rows[0]) < _MIN_HEADER_CELLS:
        return None
    top = rows[0]
    if any(_DIGIT_RE.search(c) or c.endswith(":") for c in top):
        return None
    below = [r for r in rows[1:] if len(r) >= 2]
    if not below or sum(len(r) == len(top) for r in below) < _HEADER_SHARE * len(below):
        return None
    return top


def table_rows(members: list[Line]) -> list[str]:
    """Render a region's lines as rows, naming cells only under a clear header row."""
    rows = [list(m.cells) if len(m.cells) >= 2 else [m.text] for m in members]
    header = _header(rows)
    out = []
    for k, r in enumerate(rows):
        if header is not None and k > 0 and len(r) == len(header):
            out.extend(render_rows(header, [r]))
        else:
            out.append(" | ".join(c for c in r if c))
    return out


def _ruled_regions(lines: list[Line], doc: Any, taken: set[int]) -> list[list[int]]:
    """Bordered tables found by find_tables()' default ruling-line strategy."""
    regions = []
    for page_no in sorted({ln.page for ln in lines}):
        for t in doc[page_no - 1].find_tables().tables:
            if t.row_count < 2 or t.col_count < 2:
                continue
            x0, y0, x1, y1 = t.bbox
            inside = [
                k
                for k, ln in enumerate(lines)
                if ln.page == page_no
                and k not in taken
                and x0 <= (ln.x0 + ln.x1) / 2 <= x1
                and y0 <= (ln.y0 + ln.y1) / 2 <= y1
            ]
            if len(inside) >= 2:
                regions.append(inside)
                taken.update(inside)
    return regions


def apply_tables(lines: list[Line], doc: Any) -> list[Line]:
    """Replace each table region's lines with rendered row lines tagged with a table id.

    A table that starts a page straight after a table that ended the previous page keeps
    the same id, so a table broken across pages becomes one node.
    """
    regions = find_table_regions(lines)
    taken = {k for r in regions for k in r}
    regions = sorted(regions + _ruled_regions(lines, doc, taken), key=lambda r: r[0])
    if not regions:
        return lines
    first_on_page: dict[int, int] = {}
    last_on_page: dict[int, int] = {}
    for idx, ln in enumerate(lines):
        first_on_page.setdefault(ln.page, idx)
        last_on_page[ln.page] = idx

    out: list[Line] = []
    cursor = 0
    table_id = -1
    prev_end: int | None = None
    for region in regions:
        page_no = lines[region[0]].page
        top = first_on_page[page_no]
        continues = (
            prev_end is not None
            and region[0] - top <= _MAX_PLAIN_RUN
            and top >= cursor
            and not any(is_exhibit_label(lines[k].text) for k in range(top, region[0]))
            and lines[prev_end].page == page_no - 1
            and prev_end == last_on_page[page_no - 1]
        )
        if continues:
            region = list(range(top, region[0])) + region  # section rows atop the next page
        out.extend(lines[cursor : region[0]])
        members = [lines[k] for k in region]
        bbox = (
            min(m.x0 for m in members) - _CLIP_MARGIN,
            min(m.y0 for m in members) - _CLIP_MARGIN,
            max(m.x1 for m in members) + _CLIP_MARGIN,
            max(m.y1 for m in members) + _CLIP_MARGIN,
        )
        texts = table_rows(members)
        if not continues:
            table_id += 1
        step = (bbox[3] - bbox[1]) / max(len(texts), 1)
        for r, text in enumerate(texts):
            y = bbox[1] + r * step
            out.append(
                replace(
                    members[0],
                    x0=bbox[0],
                    x1=bbox[2],
                    y0=y,
                    y1=y + step,
                    text=text,
                    col_gaps=0,
                    table=table_id,
                )
            )
        cursor = region[-1] + 1
        prev_end = region[-1]
    out.extend(lines[cursor:])
    return out

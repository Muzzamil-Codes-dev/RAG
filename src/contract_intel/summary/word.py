"""A checked summary as a Word document."""

from __future__ import annotations

import re
from collections.abc import Sequence
from io import BytesIO
from typing import Any

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from contract_intel.summary.document import SourceDocument
from contract_intel.summary.summariser import Point, Summary

LEAF, INK, SOFT = RGBColor(0x1F, 0x4B, 0x3C), RGBColor(0x24, 0x33, 0x2D), RGBColor(0x54, 0x64, 0x5C)
LINE = "DBE3D6"
FONT = "Calibri"
FACT_COLUMNS = (Cm(4), Cm(10.6), Cm(2.4))
_NOT_ALLOWED_IN_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


def to_docx(summary: Summary, document: SourceDocument) -> bytes:
    doc = Document()
    _set_up(doc, summary.title)
    doc.add_heading(_clean(summary.title), 0)
    count = len(document.pages)
    _small(doc.add_paragraph(), f"Summary of {document.title}, {count} page{'s'[: count != 1]}")
    if summary.overview:
        doc.add_paragraph(_clean(summary.overview))
    if summary.key_facts:
        doc.add_heading("Key facts", 1)
        _facts(doc, summary.key_facts)
    _points(doc, "Main points", summary.main_points)
    _points(doc, "Things to watch", summary.watch)
    if summary.unclear:
        doc.add_heading("What the document leaves unclear", 1)
        for text in summary.unclear:
            doc.add_paragraph(_clean(text), style="List Bullet")
    doc.add_heading("About this summary", 1)
    _small(doc.add_paragraph(), _about(summary))
    out = BytesIO()
    doc.save(out)
    return out.getvalue()


def _about(summary: Summary) -> str:
    text = (
        "Written by AI. For every item with a page number, software confirmed that a supporting "
        "quote and its numbers are on that page. The overview"
        + (" and the unclear points describe" if summary.unclear else " describes")
        + " the document as a whole, and only the numbers were checked. "
    )
    if summary.left_out:
        points = "1 item was" if summary.left_out == 1 else f"{summary.left_out} items were"
        text += f"{points} left out because the check failed. "
    return text + "Read the original before you rely on it."


def _set_up(doc: Any, title: str) -> None:
    page = doc.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = Cm(2)
    page.top_margin = page.bottom_margin = Cm(1.8)
    doc.core_properties.title = _clean(title)[:255]
    doc.core_properties.author = "Contract Intelligence"
    doc.core_properties.comments = ""
    for name, size, colour, before, after in (
        ("Normal", 11, INK, 0, 6),
        ("List Bullet", 11, INK, 0, 4),
        ("Title", 22, LEAF, 0, 2),
        ("Heading 1", 14, LEAF, 14, 4),
    ):
        style = doc.styles[name]
        style.font.name, style.font.size, style.font.color.rgb = FONT, Pt(size), colour
        # Headings name theme fonts, which would win over the font set above.
        fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
        for key in [k for k in fonts.attrib if k.endswith("Theme")]:
            del fonts.attrib[key]
        for script in ("w:hAnsi", "w:eastAsia", "w:cs"):
            fonts.set(qn(script), FONT)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
    # python-docx starts from a Word 2010 file, which Word opens in "Compatibility Mode".
    for setting in doc.settings.element.iter(qn("w:compatSetting")):
        if setting.get(qn("w:name")) == "compatibilityMode":
            setting.set(qn("w:val"), "15")
    border = doc.styles["Title"].element.pPr.find(qn("w:pBdr"))
    if border is not None:
        border.getparent().remove(border)


def _facts(doc: Any, facts: Sequence[Point]) -> None:
    table = doc.add_table(rows=0, cols=3)
    table.alignment, table.autofit = WD_TABLE_ALIGNMENT.LEFT, False
    _rules_between_rows(table)
    for column, width in zip(table.columns, FACT_COLUMNS, strict=True):
        column.width = width
    for fact in facts:
        cells = table.add_row().cells
        for cell, width in zip(cells, FACT_COLUMNS, strict=True):
            cell.width = width
            cell.paragraphs[0].paragraph_format.space_before = Pt(3)
            cell.paragraphs[0].paragraph_format.space_after = Pt(3)
        cells[0].paragraphs[0].add_run(_clean(fact.label)).bold = True
        cells[1].paragraphs[0].add_run(_clean(fact.text))
        _small(cells[2].paragraphs[0], f"Page {fact.page}")


def _points(doc: Any, heading: str, points: Sequence[Point]) -> None:
    if not points:
        return
    doc.add_heading(heading, 1)
    for point in points:
        paragraph = doc.add_paragraph(_clean(point.text), style="List Bullet")
        _small(paragraph, f"  (page {point.page})")


def _small(paragraph: Any, text: str) -> None:
    run = paragraph.add_run(_clean(text))
    run.font.size, run.font.color.rgb = Pt(9.5), SOFT


def _rules_between_rows(table: Any) -> None:
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom", "insideH"):
        line = OxmlElement(f"w:{edge}")
        for key, value in (("val", "single"), ("sz", "4"), ("space", "0"), ("color", LINE)):
            line.set(qn(f"w:{key}"), value)
        borders.append(line)
    table._tbl.tblPr.append(borders)


def _clean(text: str) -> str:
    return _NOT_ALLOWED_IN_XML.sub("", text)

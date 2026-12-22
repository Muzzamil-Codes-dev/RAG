"""Any PDF as page texts. Nothing is kept: the file exists only while it is being read."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from contract_intel.documents.library import UploadError, check_bytes, check_pdf, clean_title
from contract_intel.ingestion.extract import extract_pdf

MIN_WORDS = 50


@dataclass(frozen=True)
class SourceDocument:
    title: str  # from the file name
    pages: tuple[str, ...]  # pages[0] is page 1; a page without text is empty

    @property
    def text(self) -> str:
        return "\n".join(self.pages)


def read_document(data: bytes, filename: str) -> SourceDocument:
    """Raises UploadError, with a message for the user, when the PDF cannot be summarised."""
    check_bytes(data)
    with TemporaryDirectory(prefix="summary-") as folder:
        pdf = Path(folder) / "document.pdf"
        pdf.write_bytes(data)
        check_pdf(pdf)
        extracted = extract_pdf(pdf)
    lines = defaultdict(list)
    for placed in extracted.content.lines:
        lines[placed.line.page].append(placed)
    text = extracted.content.text
    pages = tuple(
        text[lines[n][0].char_start : lines[n][-1].char_end] if lines[n] else ""
        for n in range(1, extracted.content.page_count + 1)
    )
    if sum(len(p.split()) for p in pages) < MIN_WORDS:
        raise UploadError("There is too little text in this PDF to summarise.")
    return SourceDocument(clean_title(filename, "Document"), pages)

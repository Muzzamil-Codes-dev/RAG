"""The contracts a server can answer about: the fixed corpus, plus uploads.

Each upload gets its own index. BM25 statistics depend on the corpus they are computed
over, so adding uploads to the evaluated index would change its results.
"""

from __future__ import annotations

import re
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pymupdf

from contract_intel.generation.evidence import Retrieve
from contract_intel.ingestion.extract import extract_pdf
from contract_intel.ingestion.pipeline import parse_contract
from contract_intel.retrieval.corpus import CorpusContract

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_UPLOAD_PAGES = 200
MIN_CLAUSES = 3
UPLOAD_ID = re.compile(r"^U(\d{3})$")


class UploadError(ValueError):
    """The file cannot be used. The message is safe to show to the person uploading."""


@dataclass
class ContractEntry:
    contract_id: str
    title: str
    contract_type: str
    pdf: Path
    pages: int
    parties: str = ""
    uploaded: bool = False


class ContractLibrary:
    def __init__(
        self,
        corpus: dict[str, Any],
        retrieve: Retrieve,
        entries: dict[str, ContractEntry],
        upload_dir: Path,
        index_contract: Callable[[CorpusContract], Retrieve],
    ) -> None:
        self.corpus = corpus
        self.entries = entries
        self._base = retrieve
        self._dir = upload_dir
        self._index = index_contract
        self._uploads: dict[str, Retrieve] = {}
        self._lock = threading.Lock()

    def retrieve(self, query: str, k: int, contract_id: str | None) -> list[tuple[Any, float]]:
        own = self._uploads.get(contract_id) if contract_id else None
        return (own or self._base)(query, k, contract_id)

    def restore_uploads(self) -> list[str]:
        """Load earlier uploads. Returns the files that could not be read."""
        failed = []
        for pdf in sorted(self._dir.glob("U*.pdf")):
            if not UPLOAD_ID.match(pdf.stem):
                continue
            title_file = pdf.with_suffix(".title.txt")
            title = title_file.read_text(encoding="utf-8") if title_file.exists() else pdf.stem
            try:
                self._register(pdf.stem, pdf, title)
            except (UploadError, RuntimeError, ValueError):
                failed.append(pdf.name)
        return failed

    def add_upload(self, data: bytes, filename: str) -> ContractEntry:
        check_bytes(data)
        title = clean_title(filename)
        with self._lock:
            self._dir.mkdir(parents=True, exist_ok=True)
            contract_id = self._next_id()
            pdf = self._dir / f"{contract_id}.pdf"
            pdf.write_bytes(data)
            try:
                entry = self._register(contract_id, pdf, title)
            except BaseException:
                pdf.unlink(missing_ok=True)
                raise
            pdf.with_suffix(".title.txt").write_text(title, encoding="utf-8")
            return entry

    def _next_id(self) -> str:
        used = [int(m[1]) for p in self._dir.glob("U*.pdf") if (m := UPLOAD_ID.match(p.stem))]
        number = max(used, default=0) + 1
        if number > 999:
            raise UploadError("There is no room for more uploads.")
        return f"U{number:03d}"

    def _register(self, contract_id: str, pdf: Path, title: str) -> ContractEntry:
        check_pdf(pdf)
        parsed = parse_contract(contract_id, pdf, "uploaded")
        if len(parsed.clauses) < MIN_CLAUSES:
            raise UploadError("No clauses were found. Is this a contract?")
        contract = CorpusContract(
            contract_id, extract_pdf(pdf).content, parsed.clauses, parsed.to_json()
        )
        retrieve = self._index(contract)
        self.corpus[contract_id] = contract
        self._uploads[contract_id] = retrieve
        entry = ContractEntry(
            contract_id, title, "uploaded", pdf, parsed.contract.page_count, uploaded=True
        )
        self.entries[contract_id] = entry
        return entry


def check_bytes(data: bytes) -> None:
    """Refuse what is not worth writing to disk."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise UploadError(f"The file is larger than {MAX_UPLOAD_BYTES // 1024 // 1024} MB.")
    if not data.startswith(b"%PDF-"):
        raise UploadError("The file is not a PDF.")


def check_pdf(pdf: Path) -> None:
    """Refuse a PDF that cannot be opened, is too long or holds no text."""
    try:
        with pymupdf.open(pdf) as doc:
            if doc.needs_pass:
                raise UploadError("The PDF is password protected.")
            if doc.page_count > MAX_UPLOAD_PAGES:
                raise UploadError(f"The PDF has more than {MAX_UPLOAD_PAGES} pages.")
            if not any(page.get_text().strip() for page in doc):
                raise UploadError("The PDF has no text layer. Scanned documents are not supported.")
    except pymupdf.FileDataError as err:
        raise UploadError("The PDF is damaged and cannot be opened.") from err


def clean_title(filename: str, default: str = "Uploaded contract") -> str:
    stem = Path(filename.replace("\\", "/")).stem
    return re.sub(r"[^\w\s.,&()'-]", " ", stem).strip()[:120] or default

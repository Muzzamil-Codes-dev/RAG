# PDF to Word summary: implementation plan

**Goal:** upload a PDF, download a checked summary as Word.
**Spec:** `docs/superpowers/specs/2026-12-22-pdf-to-word-summary-design.md`

**Constraints:** no paid call outside the ledger; no document text in logs; nothing kept on disk; `summary` never imports `api` or `evaluation`; no em dashes; question answering is untouched, so replay stays 90/90.

## Review focus

- A quote that runs over a page break, or that also appears on an earlier page.
- Control characters in extracted text, which Word files cannot hold.
- A file name with quotes, slashes or non-English letters in the download header.
- A document that tries to give the model instructions, or closes its own tag.
- A model reply that is cut off, or in which every point fails.

## Tasks

- [x] **1. Reading and checking.** `read_document(data, filename) -> SourceDocument`; `check_bytes`, `check_pdf`, `clean_title` shared from `documents/library.py`; `Summariser.estimate_usd(doc)`, `Summariser.summarise(doc) -> Summary`. Tests in `tests/unit/test_summary.py`.
- [x] **2. Word.** `to_docx(summary, doc) -> bytes`. Tests open the file again with `python-docx`.
- [x] **3. API.** Both routes, wired in `serving/services.py`. Tests in `tests/integration/test_summaries_api.py`.
- [x] **4. Page.** `#/summary`, with tests in `SummaryPage.test.tsx`.
- [x] **5. Real documents.** Two dev contracts and one PDF that is not a contract; look at the rendered Word files; compare estimated and real cost.
- [x] **6. Docs and checks.**

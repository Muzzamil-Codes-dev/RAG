"""Contracts: list, upload, clauses, page images and quote positions."""

from __future__ import annotations

from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, File, HTTPException, Query, Request, Response, UploadFile
from starlette.concurrency import run_in_threadpool

from contract_intel.api.deps import LibraryDep
from contract_intel.api.schemas import ClauseInfo, ContractInfo, HighlightInfo
from contract_intel.documents.library import (
    MAX_UPLOAD_BYTES,
    ContractEntry,
    ContractLibrary,
    UploadError,
)
from contract_intel.documents.pages import locate_quote, render_page

router = APIRouter(prefix="/contracts")
LOCAL_NAMES = {"localhost", "127.0.0.1", "::1"}


@router.get("")
def list_contracts(library: LibraryDep) -> list[ContractInfo]:
    return [_info(e) for _, e in sorted(library.entries.items())]


@router.post("", status_code=201)
async def upload_contract(
    request: Request, library: LibraryDep, file: Annotated[UploadFile, File()]
) -> ContractInfo:
    # A form post needs no CORS preflight, so another site could send one. Refuse those.
    origin = request.headers.get("origin")
    if origin and urlsplit(origin).hostname not in LOCAL_NAMES:
        raise HTTPException(403, "uploads are accepted from this machine only")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    try:
        entry = await run_in_threadpool(library.add_upload, data, file.filename or "")
    except UploadError as err:
        raise HTTPException(422, str(err)) from err
    return _info(entry)


@router.get("/{contract_id}/pages/{page}")
def page_image(contract_id: str, page: int, library: LibraryDep) -> Response:
    try:
        png = render_page(_entry(library, contract_id).pdf, page)
    except IndexError as err:
        raise HTTPException(404, str(err)) from err
    return Response(png, media_type="image/png", headers={"Cache-Control": "max-age=3600"})


@router.get("/{contract_id}/clauses/{clause_id:path}")
def clause(contract_id: str, clause_id: str, library: LibraryDep) -> ClauseInfo:
    _entry(library, contract_id)
    found = next((c for c in library.corpus[contract_id].clauses if c.clause_id == clause_id), None)
    if found is None:
        raise HTTPException(404, f"no clause {clause_id}")
    return ClauseInfo(
        clause_id=clause_id,
        heading=" > ".join(found.heading_path),
        page_start=found.page_start,
        page_end=found.page_end,
        text=found.text,
    )


@router.get("/{contract_id}/highlights")
def highlights(
    contract_id: str,
    library: LibraryDep,
    clause_id: str,
    quote: Annotated[str, Query(max_length=6000)],
) -> list[HighlightInfo]:
    """Where a quote sits. Looks on the clause's own pages, then one page past them, because
    a clause record ends before its sub-clauses do."""
    entry, info = _entry(library, contract_id), clause(contract_id, clause_id, library)
    own = range(info.page_start, info.page_end + 1)
    found = locate_quote(entry.pdf, quote, own) or locate_quote(
        entry.pdf, quote, [info.page_end + 1]
    )
    return [HighlightInfo(page=h.page, rects=h.rects) for h in found]


def _entry(library: ContractLibrary, contract_id: str) -> ContractEntry:
    entry = library.entries.get(contract_id)
    if entry is None:
        raise HTTPException(404, f"no contract {contract_id}")
    return entry


def _info(e: ContractEntry) -> ContractInfo:
    return ContractInfo(
        contract_id=e.contract_id,
        title=e.title,
        contract_type=e.contract_type,
        parties=e.parties,
        pages=e.pages,
        uploaded=e.uploaded,
    )

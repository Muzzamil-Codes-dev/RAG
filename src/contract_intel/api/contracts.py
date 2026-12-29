"""Contracts: list, upload, clauses, page images and quote positions."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from starlette.concurrency import run_in_threadpool

from contract_intel.accounts.store import Account
from contract_intel.api.deps import AccountDep, LibraryDep, may_see, spends
from contract_intel.api.schemas import ClauseInfo, ContractInfo, HighlightInfo, HighlightRequest
from contract_intel.documents.library import (
    MAX_UPLOAD_BYTES,
    ContractEntry,
    ContractLibrary,
    UploadError,
)
from contract_intel.documents.pages import locate_quote, render_page

router = APIRouter(prefix="/contracts")


@router.get("")
def list_contracts(library: LibraryDep, account: AccountDep) -> list[ContractInfo]:
    return [_info(e) for _, e in sorted(library.entries.items()) if may_see(account, e)]


@router.post("", status_code=201, dependencies=[Depends(spends("upload"))])
async def upload_contract(
    library: LibraryDep, account: AccountDep, file: Annotated[UploadFile, File()]
) -> ContractInfo:
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    try:
        entry = await run_in_threadpool(library.add_upload, data, file.filename or "", account.id)
    except UploadError as err:
        raise HTTPException(422, str(err)) from err
    return _info(entry)


@router.get("/{contract_id}/pages/{page}")
def page_image(contract_id: str, page: int, library: LibraryDep, account: AccountDep) -> Response:
    entry = _entry(library, contract_id, account)
    try:
        png = render_page(entry.pdf, page)
    except IndexError as err:
        raise HTTPException(404, str(err)) from err
    # Someone else may use this browser next, so an upload is never kept in it.
    keep = "no-store" if entry.uploaded else "private, max-age=3600"
    return Response(png, media_type="image/png", headers={"Cache-Control": keep})


@router.get("/{contract_id}/clauses/{clause_id:path}")
def clause(
    contract_id: str, clause_id: str, library: LibraryDep, account: AccountDep
) -> ClauseInfo:
    _entry(library, contract_id, account)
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


@router.post("/{contract_id}/highlights")
def highlights(
    contract_id: str, wanted: HighlightRequest, library: LibraryDep, account: AccountDep
) -> list[HighlightInfo]:
    """Where a quote sits. The quote comes in the body, because addresses are logged.

    Looks on the clause's own pages, then one page past them, because a clause record ends
    before its sub-clauses do."""
    entry = _entry(library, contract_id, account)
    info = clause(contract_id, wanted.clause_id, library, account)
    own = range(info.page_start, info.page_end + 1)
    found = locate_quote(entry.pdf, wanted.quote, own) or locate_quote(
        entry.pdf, wanted.quote, [info.page_end + 1]
    )
    return [HighlightInfo(page=h.page, rects=h.rects) for h in found]


def _entry(library: ContractLibrary, contract_id: str, account: Account) -> ContractEntry:
    entry = library.entries.get(contract_id)
    if entry is None or not may_see(account, entry):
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

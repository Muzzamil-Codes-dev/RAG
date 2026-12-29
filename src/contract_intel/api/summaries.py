"""A Word summary of one PDF. The file is read for the request and never stored."""

from __future__ import annotations

import time
import uuid
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from starlette.concurrency import run_in_threadpool

from contract_intel.agent.budget import BudgetExceeded
from contract_intel.api.deps import ServicesDep, get_account, spends
from contract_intel.api.errors import explain
from contract_intel.api.request_log import log_request
from contract_intel.api.schemas import SummaryEstimate
from contract_intel.documents.library import MAX_UPLOAD_BYTES, UploadError
from contract_intel.providers.base import ProviderError
from contract_intel.summary.document import SourceDocument, read_document
from contract_intel.summary.summariser import Summariser, Summary, SummaryError, TooExpensive
from contract_intel.summary.word import to_docx

router = APIRouter(prefix="/summaries", dependencies=[Depends(get_account)])
WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


async def _document(file: Annotated[UploadFile, File()]) -> SourceDocument:
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    try:
        return await run_in_threadpool(read_document, data, file.filename or "")
    except UploadError as err:
        raise HTTPException(422, str(err)) from err


def _summariser(services: ServicesDep) -> Summariser:
    if services.summariser is None:
        raise HTTPException(503, "summaries are not set up")
    return services.summariser


DocumentDep = Annotated[SourceDocument, Depends(_document)]
SummariserDep = Annotated[Summariser, Depends(_summariser)]


@router.post("/estimate", dependencies=[Depends(spends("estimate"))])
def estimate(summariser: SummariserDep, document: DocumentDep) -> SummaryEstimate:
    """What a summary would cost. Free."""
    try:
        usd = summariser.estimate_usd(document)
    except TooExpensive as err:
        raise HTTPException(422, str(err)) from err
    return SummaryEstimate(title=document.title, pages=len(document.pages), cost_usd=round(usd, 4))


@router.post(
    "",
    response_class=Response,
    responses={200: {"content": {WORD: {}}}},
    dependencies=[Depends(spends("summary"))],
)
def summarise(summariser: SummariserDep, document: DocumentDep) -> Response:
    start = time.perf_counter()
    try:
        summary = summariser.summarise(document)
    except TooExpensive as err:
        raise HTTPException(422, str(err)) from err
    except SummaryError as err:
        raise HTTPException(502, str(err)) from err
    except (BudgetExceeded, ProviderError) as err:
        status, message = explain(err)
        raise HTTPException(status, message) from err
    word = to_docx(summary, document)
    _log(summary, document, round((time.perf_counter() - start) * 1000, 1))
    name = quote(f"{document.title} summary.docx")
    return Response(
        word,
        media_type=WORD,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{name}",
            "Cache-Control": "no-store",
            "X-Cost-Usd": f"{summary.usage.cost_usd:.6f}",
            "X-Left-Out": str(summary.left_out),
        },
    )


def _log(summary: Summary, document: SourceDocument, latency_ms: float) -> None:
    log_request(
        {
            "event": "summary",
            "request_id": uuid.uuid4().hex,
            "pages": len(document.pages),
            "kept": sum(map(len, (summary.key_facts, summary.main_points, summary.watch))),
            "left_out": summary.left_out,
            "tokens_in": summary.usage.input_tokens,
            "tokens_out": summary.usage.output_tokens,
            "cost_usd": round(summary.usage.cost_usd, 6),
            "latency_ms": latency_ms,
            "model": summary.usage.model,
        }
    )

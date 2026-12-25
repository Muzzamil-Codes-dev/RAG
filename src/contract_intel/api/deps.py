"""What the routes need from the running app."""

from __future__ import annotations

from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Request

from contract_intel.documents.library import ContractLibrary
from contract_intel.serving.answer_cache import CachedAnswerer
from contract_intel.serving.services import Services
from contract_intel.serving.usage import UsageStore

LOCAL_NAMES = {"localhost", "127.0.0.1", "::1"}


def local_only(request: Request) -> None:
    """A form post needs no CORS preflight, so another site could send one. Refuse those."""
    origin = request.headers.get("origin")
    if origin and urlsplit(origin).hostname not in LOCAL_NAMES:
        raise HTTPException(403, "uploads are accepted from this machine only")


def get_services(request: Request) -> Services:
    services: Services | None = request.app.state.services
    if services is None:
        raise HTTPException(503, f"service not loaded: {request.app.state.load_error}")
    return services


def get_answerer(request: Request, _: Annotated[Services, Depends(get_services)]) -> CachedAnswerer:
    answerer: CachedAnswerer = request.app.state.answerer
    return answerer


def get_library(services: Annotated[Services, Depends(get_services)]) -> ContractLibrary:
    if services.library is None:
        raise HTTPException(503, "no contract library is loaded")
    return services.library


def get_usage(request: Request) -> UsageStore | None:
    store: UsageStore | None = request.app.state.usage
    return store


ServicesDep = Annotated[Services, Depends(get_services)]
AnswererDep = Annotated[CachedAnswerer, Depends(get_answerer)]
UsageDep = Annotated[UsageStore | None, Depends(get_usage)]
LibraryDep = Annotated[ContractLibrary, Depends(get_library)]

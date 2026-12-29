"""What the routes need from the running app, and what the person asking may do."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, Request

from contract_intel.accounts.access import Access, Paid
from contract_intel.accounts.store import Account
from contract_intel.documents.library import ContractEntry, ContractLibrary
from contract_intel.serving.answer_cache import CachedAnswerer
from contract_intel.serving.services import Services
from contract_intel.serving.usage import UsageStore


def get_access(request: Request) -> Access:
    access: Access | None = getattr(request.app.state, "access", None)
    if access is None:
        raise HTTPException(503, "Sign-in is not available right now.")
    return access


def get_account(request: Request) -> Account:
    """Set by the gate. Asking again here keeps a route closed if the gate is ever missing."""
    account: Account | None = getattr(request.state, "account", None)
    if account is None:
        raise HTTPException(401, "Sign in to go on.")
    return account


def admin_only(account: Annotated[Account, Depends(get_account)]) -> None:
    if not account.is_admin:
        raise HTTPException(403, "Only an admin can see this.")


def spends(what: Paid) -> Callable[..., None]:
    """Counts one use against the person's daily share, before the work starts."""

    def count(
        account: Annotated[Account, Depends(get_account)],
        access: Annotated[Access, Depends(get_access)],
    ) -> None:
        access.spend(account, what)

    return count


def may_see(account: Account, entry: ContractEntry) -> bool:
    """An upload belongs to one person, and an admin is no exception. One from before there
    were accounts has no owner, so only an admin can still reach it."""
    if not entry.uploaded:
        return True
    return entry.owner == account.id if entry.owner else account.is_admin


def get_services(request: Request) -> Services:
    services: Services | None = request.app.state.services
    if services is None:  # /status tells an admin why
        raise HTTPException(503, "The server started without its data.")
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


AccessDep = Annotated[Access, Depends(get_access)]
AccountDep = Annotated[Account, Depends(get_account)]
ServicesDep = Annotated[Services, Depends(get_services)]
AnswererDep = Annotated[CachedAnswerer, Depends(get_answerer)]
UsageDep = Annotated[UsageStore | None, Depends(get_usage)]
LibraryDep = Annotated[ContractLibrary, Depends(get_library)]

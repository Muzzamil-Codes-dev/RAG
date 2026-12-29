"""/auth: signing up, signing in, codes and passwords. The rules are in accounts/access.py.

Each form gives back a ticket. The ticket and the code from the email together sign you in.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from contract_intel.accounts.access import Letter, event
from contract_intel.accounts.passwords import PasswordProblem
from contract_intel.accounts.settings import clean_email
from contract_intel.accounts.store import SESSION_LIFE_S, Role
from contract_intel.api.deps import AccessDep, AccountDep
from contract_intel.api.gate import session_token, visitor

router = APIRouter(prefix="/auth")
FORMS_PER_NETWORK, CODES_PER_NETWORK = 20, 30

Text = Annotated[str, Field(max_length=256)]
Token = Annotated[str, Field(max_length=2048)]


class _Body(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class EmailForm(_Body):
    email: Text
    captcha: Token


class PasswordForm(EmailForm):
    password: Text


class TicketForm(_Body):
    ticket: Text


class CodeForm(TicketForm):
    code: Annotated[str, Field(max_length=16)]


class ResetForm(CodeForm):
    password: Text


class Ticket(BaseModel):
    ticket: str


class Me(BaseModel):
    email: str
    role: Role


class Config(BaseModel):
    captcha_site_key: str
    mail: Literal["sent", "local_folder"]


@router.get("/config")
def config(access: AccessDep) -> Config:
    s = access.settings
    return Config(captcha_site_key=s.turnstile_site_key, mail="sent" if s.smtp else "local_folder")


@router.post("/register")
def register(
    form: PasswordForm, request: Request, access: AccessDep, later: BackgroundTasks
) -> Ticket:
    email = _person(form, "register", request, access)
    try:
        ticket, letter = access.register(email, form.password)
    except PasswordProblem as err:
        raise HTTPException(422, str(err)) from err
    return _reply(ticket, letter, access, later)


@router.post("/login")
def login(
    form: PasswordForm, request: Request, access: AccessDep, later: BackgroundTasks
) -> Ticket:
    email = _person(form, "login", request, access)
    ticket, letter = access.login(email, form.password, visitor(request))
    return _reply(ticket, letter, access, later)


@router.post("/forgot")
def forgot(form: EmailForm, request: Request, access: AccessDep, later: BackgroundTasks) -> Ticket:
    email = _person(form, "forgot", request, access)
    return _reply(*access.forgot(email), access, later)


@router.post("/resend", status_code=204)
def resend(form: TicketForm, request: Request, access: AccessDep, later: BackgroundTasks) -> None:
    """Says nothing about whether the ticket still works."""
    access.slow_down("form", visitor(request), FORMS_PER_NETWORK)
    later.add_task(access.deliver, access.resend(form.ticket))


@router.post("/verify")
def verify(form: CodeForm, request: Request, response: Response, access: AccessDep) -> Me:
    access.slow_down("code", visitor(request), CODES_PER_NETWORK)
    token, account = access.verify(form.ticket, form.code.strip())
    s = access.settings
    if old := session_token(request.scope, s):  # its cookie is replaced, so nobody can end it
        access.store.end_session(old)
    response.set_cookie(
        s.cookie, token, max_age=SESSION_LIFE_S, path="/",
        secure=s.secure, httponly=True, samesite="strict",
    )  # fmt: skip
    return Me(email=account.email, role=account.role)


@router.post("/reset", status_code=204)
def reset(form: ResetForm, request: Request, access: AccessDep, later: BackgroundTasks) -> None:
    access.slow_down("code", visitor(request), CODES_PER_NETWORK)
    try:
        letter = access.reset(form.ticket, form.code.strip(), form.password)
    except PasswordProblem as err:
        raise HTTPException(422, str(err)) from err
    later.add_task(access.deliver, letter)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, access: AccessDep) -> None:
    if token := session_token(request.scope, access.settings):
        access.store.end_session(token)
    _forget(response, access)


@router.post("/logout-everywhere", status_code=204)
def logout_everywhere(response: Response, account: AccountDep, access: AccessDep) -> None:
    access.store.end_all_sessions(account.email)
    event("signed_out_everywhere", account)
    _forget(response, access)


@router.get("/me")
def me(account: AccountDep) -> Me:
    return Me(email=account.email, role=account.role)


def _person(form: EmailForm, action: str, request: Request, access: AccessDep) -> str:
    """The address, once the network limit and the captcha are passed."""
    ip = visitor(request)
    access.slow_down("form", ip, FORMS_PER_NETWORK)
    if not access.captcha.check(form.captcha, ip, action):
        raise HTTPException(403, "The check that you are a person did not pass. Try it again.")
    email = clean_email(form.email)
    if email is None:
        raise HTTPException(422, "That does not look like an email address.")
    return email


def _reply(ticket: str, letter: Letter | None, access: AccessDep, later: BackgroundTasks) -> Ticket:
    later.add_task(access.deliver, letter)
    return Ticket(ticket=ticket)


def _forget(response: Response, access: AccessDep) -> None:
    s = access.settings
    response.delete_cookie(s.cookie, path="/", secure=s.secure, httponly=True, samesite="strict")

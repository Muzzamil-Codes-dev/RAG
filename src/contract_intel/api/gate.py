"""The gate in front of every route. A path is private unless it is on the public list here.

It runs before a request body is read, so a stranger cannot make the server work on a large
file. What a signed-in person may do is decided in the routes (api/deps.py).
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import sqlite3
from typing import Any
from urllib.parse import urlsplit

from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers, MutableHeaders
from starlette.exceptions import HTTPException
from starlette.requests import Request, cookie_parser
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from contract_intel.accounts.access import Access
from contract_intel.accounts.settings import LOCAL_HOSTS, Settings
from contract_intel.documents.library import MAX_UPLOAD_BYTES

log = logging.getLogger("contract_intel.api")
READS = {"GET", "HEAD"}
PUBLIC_READS = {"/", "/index.html", "/health", "/auth/config"}
PUBLIC_POSTS = {
    f"/auth/{name}"
    for name in ("register", "login", "verify", "resend", "forgot", "reset", "logout")
}
ASSETS = "/assets/"  # the built web app, which holds no secrets
TAKES_A_PDF = {"/contracts", "/summaries", "/summaries/estimate"}
MAX_BODY, MAX_PDF_BODY = 64 * 1024, MAX_UPLOAD_BYTES + 64 * 1024  # a form adds a little
BODY_WAIT_S, PDF_WAIT_S = 30.0, 300.0  # for the whole body, so that nobody can send it forever

CAPTCHA = "https://challenges.cloudflare.com"
POLICY = "; ".join(
    (
        "default-src 'none'",
        f"script-src 'self' {CAPTCHA}",
        f"frame-src {CAPTCHA}",
        "style-src 'self'",
        "img-src 'self' data: blob:",
        "font-src 'self' data:",
        "connect-src 'self'",
        "form-action 'self'",
        "base-uri 'none'",
        "frame-ancestors 'none'",
    )
)
HEADERS = {
    "Content-Security-Policy": POLICY,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), geolocation=(), microphone=(), payment=()",
}
CLOSED = "Sign-in is not available right now. Try again in a moment."


def is_public(method: str, path: str) -> bool:
    if method in READS:
        return path in PUBLIC_READS or path.startswith(ASSETS)
    return method == "POST" and path in PUBLIC_POSTS


class Gate:
    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            if scope["type"] == "lifespan":  # nothing here speaks WebSocket
                await self._app(scope, receive, send)
            return
        access: Access | None = getattr(scope["app"].state, "access", None)
        settings = access.settings if access else Settings()
        send = _with_headers(send, settings, scope["path"])
        refusal = await self._refusal(scope, access, settings)
        if refusal is not None:
            await JSONResponse({"detail": refusal[1]}, refusal[0])(scope, receive, send)
            return
        pdf = scope["path"] in TAKES_A_PDF
        limit, wait = (MAX_PDF_BODY, PDF_WAIT_S) if pdf else (MAX_BODY, BODY_WAIT_S)
        await self._app(scope, _limited(receive, limit, wait), send)

    async def _refusal(
        self, scope: Scope, access: Access | None, settings: Settings
    ) -> tuple[int, str] | None:
        headers, method, path = Headers(scope=scope), scope["method"], scope["path"]
        if not _known_host(headers, settings):
            return 400, "This server does not answer to that name."
        if method not in READS and not _same_site(headers, settings):
            return 403, "Requests from other websites are refused."
        length = headers.get("content-length", "0")
        if not length.isdigit() or int(length) > (
            MAX_PDF_BODY if path in TAKES_A_PDF else MAX_BODY
        ):
            return 413, "That is too large."
        if is_public(method, path):
            return None
        if access is None:
            return 503, CLOSED
        try:
            account = await run_in_threadpool(access.account_for, session_token(scope, settings))
        except (sqlite3.Error, OSError) as err:  # closed, never open, when in doubt
            log.error("accounts could not be read: %s", type(err).__name__)
            return 503, CLOSED
        if account is None:
            return 401, "Sign in to go on."
        scope.setdefault("state", {})["account"] = account
        return None


def session_token(scope: Scope, settings: Settings) -> str:
    return cookie_parser(Headers(scope=scope).get("cookie", "")).get(settings.cookie, "")


def visitor(request: Request) -> str:
    """The visitor's network address. One home gets a whole /64 of IPv6 addresses, so those
    count as one. Behind a proxy it is right only with the set-up in docs/SECURITY.md."""
    host = request.client.host if request.client else ""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host
    if address.version == 6:
        if address.ipv4_mapped:
            return str(address.ipv4_mapped)
        return str(ipaddress.ip_network((address, 64), strict=False))
    return host


def _known_host(headers: Headers, settings: Settings) -> bool:
    """Stops a page elsewhere from reaching this server by DNS rebinding. The container's own
    health check calls localhost."""
    try:
        name = urlsplit(f"//{headers.get('host', '')}").hostname
    except ValueError:
        return False
    return name in LOCAL_HOSTS or name == settings.host


def _same_site(headers: Headers, settings: Settings) -> bool:
    """The second lock after the SameSite cookie. Browsers always send an Origin with a POST;
    a script such as curl sends none and has no cookie that it was not given."""
    if headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
        return False
    origin = headers.get("origin")
    if origin is None:
        return True
    if settings.is_local:  # the dev server has its own port
        try:
            return urlsplit(origin).hostname in LOCAL_HOSTS
        except ValueError:
            return False
    return origin == settings.app_url


def _limited(receive: Receive, limit: int, wait_s: float) -> Receive:
    """For a body that does not say how long it is, or that arrives too slowly."""
    seen, complete = 0, False
    deadline = asyncio.get_running_loop().time() + wait_s

    async def read() -> Message:
        nonlocal seen, complete
        if complete:  # what is left is waiting for the reader to leave, which may take long
            return await receive()
        try:
            async with asyncio.timeout_at(deadline):
                message = await receive()
        except TimeoutError as err:
            raise HTTPException(408, "That took too long.", {"Connection": "close"}) from err
        seen += len(message.get("body", b""))
        if seen > limit:
            raise HTTPException(413, "That is too large.")
        complete = not message.get("more_body", False)
        return message

    return read


def _with_headers(send: Send, settings: Settings, path: str) -> Send:
    extra: dict[str, Any] = dict(HEADERS)
    if settings.secure:
        extra["Strict-Transport-Security"] = "max-age=31536000"

    async def add(message: Message) -> None:
        if message["type"] == "http.response.start":
            headers = MutableHeaders(scope=message)
            for name, value in extra.items():
                headers[name] = value
            if not path.startswith(ASSETS):
                headers.setdefault("Cache-Control", "no-store")
        await send(message)

    return add

"""Sign-in over HTTP, and what each person may reach."""

import asyncio
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from contract_intel.accounts.access import Access
from contract_intel.accounts.settings import Settings, Smtp
from contract_intel.api import gate
from contract_intel.api.app import create_app
from contract_intel.api.gate import PUBLIC_POSTS, is_public
from contract_intel.documents.library import ContractEntry, ContractLibrary
from contract_intel.serving.answer_cache import AnswerCache
from contract_intel.serving.services import Services
from tests.accounts_fakes import PASSWORD, Outbox, add_account, make_access, signed_in
from tests.agent_fakes import register
from tests.integration.test_api import CORPUS, FakeLLM, answer, retrieve

EMAIL = "ada@example.com"
PUBLIC_SITE = Settings(
    "https://contracts.example.com", "site", "secret", Smtp("m", 587, "u", "p", "a@example.com")
)


def _no_services() -> Services:
    raise FileNotFoundError("data/secret/path missing")


def app_with(access: Access, **options: Any) -> TestClient:
    options.setdefault("loader", _no_services)
    return TestClient(create_app(access=access, **options))


def code_of(access: Access) -> str:
    assert isinstance(access.mailer, Outbox)
    return access.mailer.code


def creds(**changes: str) -> dict[str, str]:
    return {"email": EMAIL, "password": PASSWORD, "captcha": "person", **changes}


# The gate


def test_every_route_is_closed_without_a_session() -> None:
    app = create_app(access=make_access(), loader=_no_services)
    with TestClient(app) as c:
        checked = 0
        for route in _all_routes(app):
            for method in route.methods:
                path = route.path.replace("{contract_id}", "C001").replace("{page}", "1")
                path = path.replace("{clause_id:path}", "C001:1")
                if is_public(method, path):
                    continue
                assert c.request(method, path).status_code == 401, (method, path)
                checked += 1
    assert checked >= 13


def _all_routes(app: Any) -> list[APIRoute]:
    """Routers may be nested, so this walks down."""
    found, todo = [], list(app.routes)
    while todo:
        r = todo.pop()
        if isinstance(r, APIRoute):
            found.append(r)
        inner = getattr(r, "routes", None) or getattr(
            getattr(r, "original_router", None), "routes", None
        )
        todo += list(inner or [])
    return found


@pytest.mark.parametrize(
    "path",
    ["/docs", "/openapi.json", "/redoc", "http://testserver//contracts", "/Contracts",
     "/contracts/",
     "/nothing", "/assets/../contracts", "/health/", "/.env", "/data/accounts.sqlite"],
)  # fmt: skip
def test_nothing_private_answers_on_an_odd_path(path: str) -> None:
    with app_with(make_access()) as c:
        r = c.get(path, follow_redirects=False)
    assert r.status_code in (401, 404), (path, r.status_code)


def test_the_public_list_is_short() -> None:
    assert {
        f"/auth/{name}"
        for name in ("register", "login", "verify", "resend", "forgot", "reset", "logout")
    } == PUBLIC_POSTS


def test_health_tells_a_stranger_nothing() -> None:
    with app_with(make_access()) as c:
        body = c.get("/health").json()
    assert body == {"status": "degraded"}


def test_an_app_that_never_started_lets_nobody_in() -> None:
    c = TestClient(create_app(loader=_no_services))  # no lifespan, so no accounts
    assert c.get("/health").status_code == 200
    assert c.get("/contracts").status_code == 503


@pytest.mark.parametrize("path", ["folder", "file/accounts.sqlite"])
def test_an_accounts_file_that_cannot_be_read_closes_the_app(tmp_path: Path, path: str) -> None:
    (tmp_path / "folder").mkdir()
    (tmp_path / "file").write_text("not a folder, so nothing can be made inside it")
    access = make_access(path=tmp_path / path)
    with app_with(access) as c:
        c.cookies.set("session", "anything")
        assert c.get("/contracts").status_code == 503
        assert c.post("/auth/login", json=creds()).status_code == 503


@pytest.mark.parametrize(
    "headers",
    [{"origin": "https://evil.example"}, {"origin": "null"}, {"sec-fetch-site": "cross-site"},
     {"origin": "https://localhost.evil.example"}, {"sec-fetch-site": "same-site"}],
)  # fmt: skip
def test_another_site_cannot_post(headers: dict[str, str]) -> None:
    with signed_in(loader=_no_services) as c:
        assert c.post("/ask", json={"question": "q"}, headers=headers).status_code == 403
        assert c.post("/auth/logout", headers=headers).status_code == 403


def test_a_public_server_accepts_only_its_own_origin_and_name() -> None:
    access = make_access(PUBLIC_SITE)
    app = create_app(access=access, loader=_no_services)
    with TestClient(app, base_url="https://contracts.example.com") as c:
        good = {"origin": "https://contracts.example.com"}
        assert c.post("/auth/logout", headers=good).status_code == 204
        for bad in ("http://contracts.example.com", "http://localhost:5173"):
            assert c.post("/auth/logout", headers={"origin": bad}).status_code == 403
        assert c.get("/health", headers={"host": "evil.example"}).status_code == 400


def test_a_large_body_is_refused_before_it_is_read() -> None:
    with signed_in(loader=_no_services) as c:
        big = b'{"question": "' + b"a" * 70_000 + b'"}'
        assert c.post("/ask", content=big).status_code == 413

        def chunks() -> Any:  # no Content-Length to go by
            for _ in range(70):
                yield b"a" * 1000

        r = c.post("/ask", content=chunks(), headers={"content-type": "application/json"})
        assert r.status_code == 413


@pytest.mark.parametrize("path", ["/auth/login", "/summaries"])
def test_a_body_that_never_ends_is_given_up(path: str, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("BODY_WAIT_S", "PDF_WAIT_S"):
        monkeypatch.setattr(gate, name, 0.2)
    c = signed_in(loader=_no_services)
    sent: list[Any] = []

    async def trickle() -> Any:  # one byte at a time, so no single wait is long
        await asyncio.sleep(0.02)
        return {"type": "http.request", "body": b"\n", "more_body": True}

    async def send(message: Any) -> None:
        sent.append(message)

    form = b"multipart/form-data; boundary=x" if path == "/summaries" else b"application/json"
    cookie = f"session={c.cookies['session']}".encode()
    headers = [(b"host", b"localhost"), (b"content-type", form), (b"cookie", cookie)]
    scope = {
        "type": "http", "method": "POST", "path": path, "raw_path": path.encode(),
        "query_string": b"", "headers": headers, "client": ("1.1.1.1", 1),
        "server": ("localhost", 80), "scheme": "http", "root_path": "", "http_version": "1.1",
    }  # fmt: skip
    with c:
        asyncio.run(asyncio.wait_for(c.app(scope, trickle, send), 5))  # type: ignore[arg-type]
    assert sent[0]["status"] == 408
    assert (b"connection", b"close") in sent[0]["headers"]


def test_every_reply_has_the_security_headers() -> None:
    access = make_access(PUBLIC_SITE)
    app = create_app(access=access, loader=_no_services)
    with TestClient(app, base_url="https://contracts.example.com") as c:
        for path in ("/health", "/contracts", "/nothing"):
            h = c.get(path).headers
            assert "default-src 'none'" in h["content-security-policy"]
            assert "frame-ancestors 'none'" in h["content-security-policy"]
            assert "unsafe-eval" not in h["content-security-policy"]
            assert h["x-content-type-options"] == "nosniff"
            assert h["referrer-policy"] == "strict-origin"
            assert "max-age" in h["strict-transport-security"]
            assert h["cache-control"] == "no-store"


# Signing up and in


def test_the_whole_way_from_sign_up_to_sign_out() -> None:
    access = make_access()
    with app_with(access) as c:
        ticket = c.post("/auth/register", json=creds()).json()["ticket"]
        assert c.get("/auth/me").status_code == 401
        r = c.post("/auth/verify", json={"ticket": ticket, "code": code_of(access)})
        assert r.status_code == 200 and r.json() == {"email": EMAIL, "role": "member"}
        cookie = r.headers["set-cookie"].lower()
        assert "httponly" in cookie and "samesite=strict" in cookie and "path=/" in cookie
        assert c.get("/auth/me").json() == {"email": EMAIL, "role": "member"}
        assert c.post("/auth/logout").status_code == 204
        assert c.get("/auth/me").status_code == 401


def test_signing_out_ends_the_session_on_the_server_too() -> None:
    access = make_access()
    with signed_in(access=access, loader=_no_services) as c:
        token = c.cookies["session"]
        c.post("/auth/logout")
        c.cookies.set("session", token)
        assert c.get("/auth/me").status_code == 401


def test_signing_in_again_ends_the_session_this_browser_had() -> None:
    access = make_access()
    with signed_in(access=access, loader=_no_services) as c:
        old = c.cookies["session"]
        ticket = c.post("/auth/login", json=creds()).json()["ticket"]
        assert access.account_for(old)  # a password alone ends nothing
        wrong = {"ticket": ticket, "code": "wrong!"}
        assert c.post("/auth/verify", json=wrong).status_code == 400
        assert access.account_for(old)
        right = {"ticket": ticket, "code": code_of(access)}
        assert c.post("/auth/verify", json=right).status_code == 200
        assert access.account_for(old) is None


def test_the_cookie_is_locked_to_https_on_a_public_server() -> None:
    access = make_access(PUBLIC_SITE)
    add_account(access)
    app = create_app(access=access, loader=_no_services)
    with TestClient(app, base_url="https://contracts.example.com") as c:
        ticket = c.post("/auth/login", json=creds()).json()["ticket"]
        r = c.post("/auth/verify", json={"ticket": ticket, "code": code_of(access)})
    cookie = r.headers["set-cookie"]
    assert cookie.startswith("__Host-session=") and "Secure" in cookie and "Domain" not in cookie


@pytest.mark.parametrize("form", ["register", "login", "forgot"])
def test_a_robot_gets_nowhere(form: str) -> None:
    access = make_access()
    add_account(access)
    body = creds(captcha="robot")
    if form == "forgot":
        del body["password"]
    with app_with(access) as c:
        r = c.post(f"/auth/{form}", json=body)
    assert r.status_code == 403
    assert isinstance(access.mailer, Outbox) and access.mailer.sent == []


def test_a_stranger_cannot_tell_who_has_an_account() -> None:
    access = make_access()
    add_account(access)
    with app_with(access) as c:
        for form, extra in (("register", {}), ("forgot", {"password": None}), ("login", {})):
            replies = []
            for email in (EMAIL, "nobody@example.com"):
                body = {**creds(email=email), **extra}
                if form == "login":
                    body["password"] = "not the right one"
                r = c.post(f"/auth/{form}", json={k: v for k, v in body.items() if v is not None})
                replies.append((r.status_code, sorted(r.json()), r.json().get("detail")))
            assert replies[0] == replies[1], form


def test_a_password_reset_over_http() -> None:
    access = make_access()
    add_account(access)
    with app_with(access) as c:
        body = {"email": EMAIL, "captcha": "person"}
        ticket = c.post("/auth/forgot", json=body).json()["ticket"]
        code = code_of(access)
        weak = {"ticket": ticket, "code": code, "password": "short"}
        assert c.post("/auth/reset", json=weak).status_code == 422
        assert c.post("/auth/reset", json={**weak, "password": "a fresh long phrase"}).is_success
        assert c.post("/auth/login", json=creds()).status_code == 401
        assert c.post("/auth/login", json=creds(password="a fresh long phrase")).is_success


def test_signing_out_everywhere() -> None:
    access = make_access()
    account = add_account(access)
    other = access.store.start_session(account.id)
    with signed_in(access=access, loader=_no_services) as c:
        assert c.post("/auth/logout-everywhere").status_code == 204
    assert access.account_for(other) is None


def test_many_requests_from_one_network_are_slowed() -> None:
    with app_with(make_access()) as c:
        codes = [
            c.post("/auth/forgot", json={"email": f"p{i}@example.com", "captcha": "person"})
            for i in range(21)
        ]
    assert [r.status_code for r in codes] == [200] * 20 + [429]


def test_a_wrong_field_does_not_send_the_password_back() -> None:
    with app_with(make_access()) as c:
        r = c.post("/auth/register", json={**creds(), "extra": "field"})
    assert r.status_code == 422 and PASSWORD not in r.text


# What each person may reach


@pytest.mark.parametrize(("role", "status"), [("member", 403), ("admin", 200)])
def test_only_an_admin_sees_the_usage(role: Any, status: int, tmp_path: Path) -> None:
    from contract_intel.serving.usage import UsageStore

    store = UsageStore(tmp_path / "u.sqlite")
    with signed_in(role, loader=_no_services, usage_store=store) as c:
        assert c.get("/usage").status_code == status


def test_only_an_admin_sees_why_the_server_is_not_well() -> None:
    with signed_in("member", loader=_no_services) as c:
        assert "secret/path" not in c.get("/status").text
        assert "secret/path" not in c.get("/contracts").text
    with signed_in("admin", loader=_no_services) as c:
        assert "secret/path" in c.get("/status").json()["error"]


def shared_app(access: Access, llm: FakeLLM) -> Any:
    corpus = {**CORPUS, "U001": CORPUS["C001"]}
    entries = {
        cid: ContractEntry(cid, cid, "supply", Path("none.pdf"), 1, uploaded=cid == "U001")
        for cid in corpus
    }
    owner = access.store.account_by_email(EMAIL)
    assert owner is not None
    entries["U001"].owner = owner.id
    library = ContractLibrary(corpus, retrieve, entries, Path("none"), lambda c: retrieve)
    services = Services(
        corpus=corpus, retrieve=retrieve, generator=llm, system_prompt="S", register=register(),
        portfolio_prompt="", library=library, public_contract_ids=frozenset(CORPUS),
    )  # fmt: skip
    return {"services": services}


@pytest.mark.parametrize("role", ["member", "admin"])
def test_an_upload_does_not_exist_for_anybody_else(role: Any) -> None:
    access = make_access()
    add_account(access)
    llm = FakeLLM(answer([("C001:2", "within thirty (30) days")], "Within 30 days."))
    options = shared_app(access, llm)
    with signed_in(role, access, "eve@example.com", **options) as c:
        assert "U001" not in c.get("/contracts").text
        quote = {"clause_id": "C001:1", "quote": "a"}
        for method, path in (
            ("GET", "pages/1"), ("GET", "clauses/C001:1"), ("POST", "highlights"),
        ):  # fmt: skip
            body = quote if method == "POST" else None
            there = c.request(method, f"/contracts/U001/{path}", json=body)
            missing = c.request(method, f"/contracts/U999/{path}", json=body)
            assert there.status_code == missing.status_code == 404
            assert there.text.replace("U001", "U999") == missing.text
        for ids in (["U001"], ["C001", "U001"]):
            for url in ("/ask", "/ask/stream"):
                r = c.post(url, json={"question": "When?", "contract_ids": ids})
                assert r.status_code == 422, r.text
    assert llm.prompts == []
    with signed_in("member", access, EMAIL, **options) as c:
        assert "U001" in c.get("/contracts").text


def test_a_saved_answer_about_an_upload_stays_with_its_owner(tmp_path: Path) -> None:
    access = make_access()
    add_account(access)
    llm = FakeLLM(answer([("C001:2", "within thirty (30) days")], "Within 30 days."))
    services = replace(
        shared_app(access, llm)["services"],
        versions={"git_sha": "abc"},  # nothing is saved without it
        retrieve=lambda query, k, _: retrieve(query, k, "C001"),
    )
    same = CORPUS["C001"]
    services.corpus["U001"] = SimpleNamespace(
        contract_id="U001", text=same.text, clauses=same.clauses, parsed={}
    )
    options = {"services": services, "cache": AnswerCache(tmp_path / "answers.sqlite")}
    ask = {"question": "When?", "contract_ids": ["U001"], "mode": "baseline"}
    with signed_in("member", access, EMAIL, **options) as c:
        assert c.post("/ask", json=ask).json()["saved_at"] is None
        assert c.post("/ask", json=ask).json()["saved_at"]
    with signed_in("member", access, "eve@example.com", **options) as c:
        r = c.post("/ask", json=ask)
    assert r.status_code == 422 and "thirty" not in r.text


def test_questions_are_limited_for_each_person() -> None:
    access = make_access()
    add_account(access)
    llm = FakeLLM(answer([("C001:2", "within thirty (30) days")], "Within 30 days."))
    options = shared_app(access, llm)
    ask = {"question": "When?", "contract_ids": ["C001"]}
    with signed_in("member", access, EMAIL, **options) as c:
        codes = [c.post("/ask", json=ask).status_code for _ in range(6)]
        assert codes == [200] * 5 + [429]
        assert c.post("/ask/stream", json=ask).status_code == 429
    with signed_in("member", access, "eve@example.com", **options) as c:
        assert c.post("/ask", json=ask).status_code == 200


def test_the_log_never_holds_an_address_a_password_or_a_code(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level("INFO", logger="contract_intel")
    access = make_access()
    with app_with(access) as c:
        ticket = c.post("/auth/register", json=creds()).json()["ticket"]
        code = code_of(access)
        c.post("/auth/verify", json={"ticket": ticket, "code": code})
        c.post("/auth/login", json=creds(password="wrong wrong wrong"))
    text = json.dumps([r.getMessage() for r in caplog.records])
    assert "signed_in" in text and "sign_in_refused" in text
    for secret in (EMAIL, PASSWORD, code, ticket):
        assert secret not in text

"""Accounts without HTTP: settings, passwords, codes, sessions and limits."""

import hashlib
import sqlite3
import subprocess
import sys
import threading
import time
from collections import Counter
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path

import pytest

from contract_intel.accounts import captcha, mail
from contract_intel.accounts.access import (
    GUESSES_A_DAY,
    GUESSES_PER_NETWORK,
    QUARTER_HOUR_S,
    Access,
    CodeRefused,
    SignInRefused,
    TooMany,
    open_access,
)
from contract_intel.accounts.passwords import PasswordProblem, Passwords, check_new_password
from contract_intel.accounts.settings import SettingsError, clean_email, read_settings
from contract_intel.accounts.store import CODE_TRIES, DAY_S, AccountStore
from tests.accounts_fakes import PASSWORD, Outbox, add_account, make_access

EMAIL = "ada@example.com"
PUBLIC = {
    "APP_URL": "https://contracts.example.com",
    "TURNSTILE_SITE_KEY": "site",
    "TURNSTILE_SECRET_KEY": "secret",
    "SMTP_HOST": "mail.example.com",
    "SMTP_USER": "u",
    "SMTP_PASSWORD": "p",
    "SMTP_FROM": "app@example.com",
}


def outbox(access: Access) -> Outbox:
    assert isinstance(access.mailer, Outbox)
    return access.mailer


def register(access: Access, email: str = EMAIL, password: str = PASSWORD) -> str:
    ticket, letter = access.register(email, password)
    access.deliver(letter)
    return ticket


# Settings


def test_a_public_server_needs_every_safety_setting() -> None:
    assert read_settings(PUBLIC).cookie == "__Host-session"
    for name in PUBLIC:
        if name == "APP_URL":
            continue
        with pytest.raises(SettingsError, match=name):
            read_settings({k: v for k, v in PUBLIC.items() if k != name})


@pytest.mark.parametrize("url", ["http://contracts.example.com", "contracts.example.com", ""])
def test_a_public_address_must_use_https(url: str) -> None:
    if url == "":
        assert read_settings({"APP_URL": url}).is_local
        return
    with pytest.raises(SettingsError):
        read_settings({**PUBLIC, "APP_URL": url})


def test_cloudflares_test_keys_are_refused_on_a_public_server() -> None:
    with pytest.raises(SettingsError, match="test key"):
        read_settings({**PUBLIC, "TURNSTILE_SECRET_KEY": captcha.TEST_SECRET})


@pytest.mark.parametrize("trusted", ["*", "10.0.0.1, *", "0.0.0.0/0", "::/0"])
def test_a_public_server_does_not_believe_everyone_about_addresses(trusted: str) -> None:
    with pytest.raises(SettingsError, match="FORWARDED_ALLOW_IPS"):
        read_settings({**PUBLIC, "FORWARDED_ALLOW_IPS": trusted})
    assert read_settings({**PUBLIC, "FORWARDED_ALLOW_IPS": "10.0.0.1,10.1.0.0/16"})
    assert read_settings({"FORWARDED_ALLOW_IPS": trusted}).is_local


@pytest.mark.parametrize(
    "url", ["https://Contracts.Example.com/", "HTTPS://contracts.example.com:443"]
)
def test_the_address_is_kept_the_way_a_browser_writes_it(url: str) -> None:
    settings = read_settings({**PUBLIC, "APP_URL": url})
    assert settings.app_url == "https://contracts.example.com"
    assert settings.cookie == "__Host-session"


def test_a_server_without_an_address_says_that_it_is_for_this_computer_only(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.delenv("APP_URL", raising=False)
    open_access()
    assert "APP_URL" in caplog.text


def test_secrets_do_not_show_when_settings_are_printed() -> None:
    text = repr(read_settings({**PUBLIC, "SMTP_PASSWORD": "hunter2-mail"}))
    assert "hunter2-mail" not in text and "'secret'" not in text


@pytest.mark.parametrize(
    "bad",
    ["", "ada", "ada@", "@x.com", "a@b", "a b@x.com", "a@x.com\nBcc: b@x.com", "a@x.com,b@x.com",
     "<a@x.com>", "a@x..com", "a@-x.com", f"{'a' * 250}@x.com", "\u0430da@example.com"],
)  # fmt: skip
def test_strange_addresses_are_refused(bad: str) -> None:
    assert clean_email(bad) is None


def test_addresses_are_compared_without_case_or_spaces() -> None:
    assert clean_email("  Ada@Example.COM ") == EMAIL


# Passwords


def test_a_password_is_stored_salted_and_only_matches_itself() -> None:
    p = Passwords()
    one, two = p.hash(PASSWORD), p.hash(PASSWORD)
    assert one != two and PASSWORD not in one
    assert p.matches(PASSWORD, one) and not p.matches(PASSWORD + "x", one)
    assert not p.matches(PASSWORD, None)
    assert not p.matches(PASSWORD, "broken")


@pytest.mark.parametrize("bad", ["short", "a" * 129, "passwordpassword", "aaaaaaaaaaaaaa",
                                 "ada@example.com", "123456789012"])  # fmt: skip
def test_weak_passwords_are_refused(bad: str) -> None:
    with pytest.raises(PasswordProblem):
        check_new_password(bad, EMAIL)


# Signing up


def test_an_account_exists_only_after_its_code() -> None:
    access = make_access()
    ticket = register(access)
    assert access.store.account_by_email(EMAIL) is None
    token, account = access.verify(ticket, outbox(access).code)
    assert account.email == EMAIL and account.role == "member"
    assert access.account_for(token) == account


def test_signing_up_twice_does_not_say_the_address_is_taken() -> None:
    access = make_access()
    add_account(access)
    ticket, letter = access.register(EMAIL, "another long phrase")
    access.deliver(letter)
    assert "already" in outbox(access).sent[-1][2]
    with pytest.raises(CodeRefused):
        access.verify(ticket, "123456")
    access.login(EMAIL, PASSWORD, "1.1.1.1")  # the old password still works


def test_nobody_can_have_you_confirm_their_sign_up() -> None:
    """An attacker signs up with your address. Your code must not open their account."""
    access = make_access()
    yours = register(access)
    code = outbox(access).code
    theirs = register(access, password="the attacker's phrase")
    with pytest.raises(CodeRefused):
        access.verify(theirs, code)
    access.verify(yours, code)
    access.login(EMAIL, PASSWORD, "1.1.1.1")
    with pytest.raises(SignInRefused):
        access.login(EMAIL, "the attacker's phrase", "1.1.1.1")


# Codes


def test_a_code_works_once() -> None:
    access = make_access()
    ticket = register(access)
    access.verify(ticket, outbox(access).code)
    with pytest.raises(CodeRefused):
        access.verify(ticket, outbox(access).code)


def test_a_code_stops_working_after_too_many_tries() -> None:
    access = make_access()
    ticket = register(access)
    code = outbox(access).code
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(CODE_TRIES):
        with pytest.raises(CodeRefused):
            access.verify(ticket, wrong)
    with pytest.raises(CodeRefused):
        access.verify(ticket, code)


def test_a_new_code_does_not_give_new_tries() -> None:
    access = make_access()
    ticket = register(access)
    for _ in range(CODE_TRIES):
        with pytest.raises(CodeRefused):
            access.verify(ticket, "wrong!")
    access.deliver(access.resend(ticket))
    with pytest.raises(CodeRefused):
        access.verify(ticket, outbox(access).code)


def test_code_guesses_for_one_address_are_limited_over_all_tickets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("contract_intel.accounts.access.CODES_A_DAY", 20)
    access = make_access()
    add_account(access)
    messages = set()
    for email in (EMAIL, "nobody@example.com"):
        for _ in range(4):  # a new ticket gives new tries, but not without end
            ticket, _ = access.forgot(email)
            for _ in range(CODE_TRIES):
                with pytest.raises(CodeRefused):
                    access.reset(ticket, "wrong!", "a brand new phrase")
        with pytest.raises(TooMany) as error:
            access.reset(access.forgot(email)[0], "wrong!", "a brand new phrase")
        messages.add(str(error.value))
    assert len(messages) == 1
    # Someone who only knows the address cannot use up the codes for signing in.
    ticket, letter = access.login(EMAIL, PASSWORD, "1.1.1.1")
    access.deliver(letter)
    access.verify(ticket, outbox(access).code)


def test_an_old_code_stops_working(monkeypatch: pytest.MonkeyPatch) -> None:
    access = make_access()
    ticket = register(access)
    now = access.store.now()
    monkeypatch.setattr(access.store, "now", lambda: now + 601)
    with pytest.raises(CodeRefused):
        access.verify(ticket, outbox(access).code)


def test_only_one_of_many_requests_at_once_can_use_a_code() -> None:
    access = make_access()
    ticket = register(access)
    code, results = outbox(access).code, Counter[str]()

    def use() -> None:
        try:
            access.verify(ticket, code)
            results["in"] += 1
        except CodeRefused:
            results["out"] += 1

    threads = [threading.Thread(target=use) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results == {"in": 1, "out": 7}


# Signing in


def test_signing_in_needs_the_password_and_then_a_code() -> None:
    access = make_access()
    add_account(access)
    ticket, letter = access.login(EMAIL, PASSWORD, "1.1.1.1")
    access.deliver(letter)
    token, _ = access.verify(ticket, outbox(access).code)
    assert access.account_for(token) is not None


def test_a_wrong_password_and_an_unknown_address_look_the_same() -> None:
    access = make_access()
    add_account(access)
    messages = set()
    for email, password in ((EMAIL, "not the password"), ("nobody@example.com", PASSWORD)):
        with pytest.raises(SignInRefused) as error:
            access.login(email, password, "1.1.1.1")
        messages.add(str(error.value))
    assert len(messages) == 1


def test_guessing_passwords_is_slowed_for_one_visitor_and_not_for_the_owner() -> None:
    access = make_access()
    add_account(access)
    for _ in range(10):
        with pytest.raises(SignInRefused):
            access.login(EMAIL, "a wrong password", "6.6.6.6")
    with pytest.raises(TooMany):
        access.login(EMAIL, PASSWORD, "6.6.6.6")
    access.login(EMAIL, PASSWORD, "1.1.1.1")


@pytest.fixture
def quick_passwords(monkeypatch: pytest.MonkeyPatch) -> None:
    """The real hash takes a fifth of a second, on purpose. Many of them are too slow."""

    def derive(_: Passwords, password: str, salt: bytes) -> bytes:
        return hashlib.sha256(salt + password.encode()).digest()

    monkeypatch.setattr(Passwords, "_derive", derive)


def test_one_network_alone_cannot_use_up_the_guesses_of_an_address() -> None:
    a_day = GUESSES_PER_NETWORK * DAY_S / QUARTER_HOUR_S
    assert a_day < GUESSES_A_DAY


@pytest.fixture
def few_guesses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("contract_intel.accounts.access.GUESSES_A_DAY", 20)


def use_up_the_guesses(access: Access, email: str) -> None:
    for n in range(20):  # each from another network
        with pytest.raises(SignInRefused):
            access.login(email, "a wrong password", f"10.0.0.{n}")


@pytest.mark.usefixtures("quick_passwords", "few_guesses")
def test_guesses_at_one_account_are_limited_whatever_the_network() -> None:
    access = make_access()
    add_account(access)
    messages = set()
    for email in (EMAIL, "nobody@example.com"):
        use_up_the_guesses(access, email)
        with pytest.raises(TooMany, match="Forgot your password") as error:
            access.login(email, PASSWORD, "1.1.1.1")
        messages.add(str(error.value))
    assert len(messages) == 1


@pytest.mark.usefixtures("quick_passwords", "few_guesses")
def test_a_reset_lets_the_owner_in_after_a_stranger_used_up_the_guesses() -> None:
    access = make_access()
    add_account(access)
    use_up_the_guesses(access, EMAIL)
    ticket, letter = access.forgot(EMAIL)
    access.deliver(letter)
    with pytest.raises(CodeRefused):
        access.reset(ticket, "wrong!", "a brand new phrase")
    with pytest.raises(TooMany):  # only a reset that worked opens it again
        access.login(EMAIL, PASSWORD, "1.1.1.1")
    access.reset(ticket, outbox(access).code, "a brand new phrase")
    access.login(EMAIL, "a brand new phrase", "1.1.1.1")


def test_the_daily_limit_is_explained_in_plain_words() -> None:
    access = make_access()
    account = add_account(access)
    for _ in range(5):
        access.spend(account, "summary")
    with pytest.raises(TooMany, match="5 summaries a day"):
        access.spend(account, "summary")


def test_a_disabled_account_is_out_at_once() -> None:
    access = make_access()
    account = add_account(access)
    token = access.store.start_session(account.id)
    access.store.set_disabled(EMAIL, True)
    assert access.account_for(token) is None
    with pytest.raises(SignInRefused):
        access.login(EMAIL, PASSWORD, "1.1.1.1")


# Resetting a password


def test_a_reset_changes_the_password_and_ends_every_session() -> None:
    access = make_access()
    account = add_account(access)
    token = access.store.start_session(account.id)
    ticket, letter = access.forgot(EMAIL)
    access.deliver(letter)
    notice = access.reset(ticket, outbox(access).code, "a brand new phrase")
    access.deliver(notice)
    assert access.account_for(token) is None
    assert "changed" in outbox(access).sent[-1][2]
    access.login(EMAIL, "a brand new phrase", "1.1.1.1")


def test_a_reset_refuses_your_address_as_the_password_and_keeps_the_code() -> None:
    access = make_access()
    add_account(access, "ada.lovelace@example.com")
    ticket, letter = access.forgot("ada.lovelace@example.com")
    access.deliver(letter)
    with pytest.raises(PasswordProblem, match="email address"):
        access.reset(ticket, outbox(access).code, "ada.lovelace@example.com")
    access.reset(ticket, outbox(access).code, "a brand new phrase")


def test_a_reset_for_an_unknown_address_sends_nothing_and_says_nothing() -> None:
    access = make_access()
    ticket, letter = access.forgot("nobody@example.com")
    access.deliver(letter)
    assert ticket and outbox(access).sent == []
    with pytest.raises(CodeRefused):
        access.reset(ticket, "123456", "a brand new phrase")


def test_a_sign_in_code_cannot_reset_a_password() -> None:
    access = make_access()
    add_account(access)
    ticket, letter = access.login(EMAIL, PASSWORD, "1.1.1.1")
    access.deliver(letter)
    with pytest.raises(CodeRefused):
        access.reset(ticket, outbox(access).code, "a brand new phrase")


def test_a_reset_code_cannot_sign_in() -> None:
    access = make_access()
    add_account(access)
    ticket, letter = access.forgot(EMAIL)
    access.deliver(letter)
    with pytest.raises(CodeRefused):
        access.verify(ticket, outbox(access).code)


# The same work for everyone, so that time says nothing


def sql_of(access: Access, call: Callable[[], object]) -> list[str]:
    """The start of each statement that a call runs, in order."""
    seen: list[str] = []
    with pytest.MonkeyPatch.context() as patch:
        real = access.store._open

        def traced() -> sqlite3.Connection:
            db = real()
            db.set_trace_callback(lambda sql: seen.append(" ".join(sql.split()[:3])))
            return db

        patch.setattr(access.store, "_open", traced)
        with suppress(SignInRefused):
            call()
    return seen


@pytest.mark.usefixtures("quick_passwords")
@pytest.mark.parametrize(
    "form", ["forgot", "register", "login", "resend after forgot", "resend after register"]
)
def test_a_known_an_unknown_and_a_disabled_address_cost_the_same_work(form: str) -> None:
    access = make_access()
    add_account(access, "known@example.com")
    add_account(access, "disabled@example.com")
    access.store.set_disabled("disabled@example.com", True)

    def work(email: str) -> list[str]:
        if form == "login":
            return sql_of(access, lambda: access.login(email, "a wrong password", "1.1.1.1"))
        if form == "forgot":
            return sql_of(access, lambda: access.forgot(email))
        if form == "register":
            return sql_of(access, lambda: access.register(email, PASSWORD))
        first = access.forgot if form.endswith("forgot") else lambda e: access.register(e, PASSWORD)
        ticket = first(email)[0]
        return sql_of(access, lambda: access.resend(ticket))

    known = work("known@example.com")
    assert "COMMIT" in known
    assert work("unknown@example.com") == known
    assert work("disabled@example.com") == known


def test_only_an_address_that_can_be_reset_gets_a_letter() -> None:
    access = make_access()
    add_account(access)
    for email in (EMAIL, "nobody@example.com"):
        ticket, letter = access.forgot(email)
        access.deliver(letter)
        access.deliver(access.resend(ticket))
    access.store.set_disabled(EMAIL, True)
    access.deliver(access.forgot(EMAIL)[1])
    assert [to for to, _, _ in outbox(access).sent] == [EMAIL, EMAIL]


# Sessions and storage


def test_many_threads_can_open_a_new_file_at_once(tmp_path: Path) -> None:
    errors: list[Exception] = []

    def first_use(store: AccountStore, together: threading.Barrier) -> None:
        together.wait()
        try:
            store.allow("k", 100, 60)
        except sqlite3.Error as err:
            errors.append(err)

    for n in range(40):
        store, together = AccountStore(tmp_path / f"{n}.sqlite"), threading.Barrier(8)
        threads = [threading.Thread(target=first_use, args=(store, together)) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    assert errors == []


def test_many_processes_can_open_a_new_file_at_once(tmp_path: Path) -> None:
    code = (
        "import sys, time; from pathlib import Path\n"
        "from contract_intel.accounts.store import AccountStore\n"
        "store = AccountStore(Path(sys.argv[1]))\n"
        "time.sleep(max(0, float(sys.argv[2]) - time.time()))\n"
        "store.allow('k', 100, 60)\n"
    )
    for n in range(5):
        args = [sys.executable, "-c", code, str(tmp_path / f"{n}.sqlite"), str(time.time() + 0.5)]
        running = [subprocess.Popen(args, stderr=subprocess.DEVNULL) for _ in range(6)]
        assert [p.wait() for p in running] == [0] * 6


def test_sessions_end(monkeypatch: pytest.MonkeyPatch) -> None:
    access = make_access()
    account = add_account(access)
    token = access.store.start_session(account.id)
    now = access.store.now()
    monkeypatch.setattr(access.store, "now", lambda: now + 25 * 3600)
    assert access.account_for(token) is None  # not used for a day


def test_a_session_in_use_still_ends_after_a_week(monkeypatch: pytest.MonkeyPatch) -> None:
    access = make_access()
    token = access.store.start_session(add_account(access).id)
    now = access.store.now()
    for hours in range(0, 7 * 24, 12):
        monkeypatch.setattr(access.store, "now", lambda h=hours: now + h * 3600)
        assert access.account_for(token) is not None, hours
    monkeypatch.setattr(access.store, "now", lambda: now + 7 * 24 * 3600 + 1)
    assert access.account_for(token) is None


def test_a_copied_database_holds_nothing_that_signs_in() -> None:
    access = make_access()
    account = add_account(access)
    token = access.store.start_session(account.id)
    ticket = register(access, "new@example.com")
    code = outbox(access).code
    with sqlite3.connect(access.store.path) as db:
        dump = "\n".join(db.iterdump())
    for secret in (token, ticket, PASSWORD, f"'{code}'"):
        assert secret not in dump


def test_the_accounts_file_is_private_to_its_owner() -> None:
    access = make_access()
    add_account(access)
    assert access.store.path.stat().st_mode & 0o077 == 0


# Limits


def test_a_limit_opens_again_after_its_window(monkeypatch: pytest.MonkeyPatch) -> None:
    access = make_access()
    now = access.store.now()
    assert [access.store.allow("k", 2, 60) for _ in range(3)] == [True, True, False]
    assert access.store.allow("other", 2, 60)
    monkeypatch.setattr(access.store, "now", lambda: now + 61)
    assert access.store.allow("k", 2, 60)


def test_paid_work_is_limited_for_members() -> None:
    access = make_access()
    account = add_account(access)
    for _ in range(5):
        access.spend(account, "summary")
    with pytest.raises(TooMany):
        access.spend(account, "summary")


# Mail and captcha


def test_the_local_outbox_writes_a_file_only_its_owner_can_read(tmp_path) -> None:  # type: ignore[no-untyped-def]
    mail.LocalOutbox(tmp_path / "outbox").send(EMAIL, "Your code", "123456")
    (letter,) = (tmp_path / "outbox").iterdir()
    assert "123456" in letter.read_text() and letter.stat().st_mode & 0o077 == 0


@pytest.mark.parametrize(
    ("reply", "ok"),
    [
        ({"success": True, "hostname": "contracts.example.com", "action": "login"}, True),
        ({"success": False}, False),
        ({"success": True, "hostname": "evil.example", "action": "login"}, False),
        ({"success": True, "hostname": "contracts.example.com", "action": "register"}, False),
        (OSError("down"), False),
        ({}, False),
    ],
)
def test_the_captcha_must_be_for_this_site_and_this_form(
    reply: object, ok: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    def post(fields: dict[str, str]) -> object:
        if isinstance(reply, Exception):
            raise reply
        return reply

    turnstile = captcha.Turnstile("secret", "contracts.example.com")
    monkeypatch.setattr(turnstile, "_post", post)
    assert turnstile.check("token", "1.1.1.1", "login") is ok
    assert turnstile.check("", "1.1.1.1", "login") is False

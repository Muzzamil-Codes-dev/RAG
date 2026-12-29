"""The rules of signing up, signing in and resetting a password.

Someone who is not signed in gets the same answer whether an address has an account or not.
Both cases also do the same reads and writes, and letters are returned instead of sent, so that
the reply does not wait for the mail server. How long it takes should say nothing either.
"""

from __future__ import annotations

import logging
import os
import smtplib
from dataclasses import dataclass, field
from typing import Literal

from contract_intel.accounts.captcha import Captcha, Turnstile
from contract_intel.accounts.mail import LocalOutbox, Mailer, SmtpMailer
from contract_intel.accounts.passwords import Passwords, check_new_password
from contract_intel.accounts.settings import Settings, read_settings
from contract_intel.accounts.store import DAY_S, Account, AccountStore, Pending, Purpose

log = logging.getLogger(__name__)
QUARTER_HOUR_S, HOUR_S = 15 * 60, 3600
# One network can make 960 tries a day, so it cannot use up an address by itself.
GUESSES_PER_NETWORK, GUESSES_A_DAY = 10, 1000
CODES_A_DAY = 100  # for one address and one kind of code, over all its tickets

Paid = Literal["question", "summary", "estimate", "upload"]
# How many, in how many seconds.
PER_PERSON: dict[Paid, tuple[tuple[int, int], ...]] = {
    "question": ((5, 60), (30, DAY_S)),
    "summary": ((5, DAY_S),),
    "estimate": ((10, 60), (50, DAY_S)),  # free, but reading a long PDF is work
    "upload": ((10, DAY_S),),
}
_PLURAL: dict[Paid, str] = {
    "question": "questions",
    "summary": "summaries",
    "estimate": "estimates",
    "upload": "uploads",
}


class AccessError(Exception):
    """The message is safe to show."""


class SignInRefused(AccessError):
    def __init__(self) -> None:
        super().__init__("That email and password do not match an account.")


class CodeRefused(AccessError):
    def __init__(self) -> None:
        super().__init__("That code is wrong or too old. Check it, or start again.")


class TooMany(AccessError):
    pass


@dataclass(frozen=True)
class Letter:
    to: str
    subject: str
    text: str


@dataclass
class Access:
    settings: Settings
    store: AccountStore
    captcha: Captcha
    mailer: Mailer
    passwords: Passwords = field(default_factory=Passwords)

    # Signing up, signing in, resetting

    def register(self, email: str, password: str) -> tuple[str, Letter | None]:
        check_new_password(password, email)
        hashed = self.passwords.hash(password)
        if self.store.has_account(email):
            ticket, _ = self.store.new_ticket("none", email)
            return ticket, self._letter(email, _ALREADY_HERE)
        ticket, code = self.store.new_ticket("register", email, hashed)
        return ticket, self._letter(email, _CONFIRM, code)

    def login(self, email: str, password: str, ip: str) -> tuple[str, Letter | None]:
        # First for each visitor, so that one stranger cannot lock the owner out.
        if not self.store.allow(f"guess:{email}:{ip}", GUESSES_PER_NETWORK, QUARTER_HOUR_S):
            raise TooMany("Too many tries. Wait 15 minutes and try again.")
        # Then for the address, whatever the network: a guesser can use many networks.
        if not self.store.allow(_guesses(email), GUESSES_A_DAY, DAY_S):
            raise TooMany(
                "Too many tries for this address today. Choose a new password with"
                ' "Forgot your password?", and you can sign in again.'
            )
        if not self.passwords.matches(password, self.store.password_of(email)):
            event("sign_in_refused")
            raise SignInRefused
        if not self.store.allow(f"login-mail:{email}", 10, HOUR_S):
            raise TooMany("Too many codes were sent. Wait an hour and try again.")
        ticket, code = self.store.new_ticket("login", email)
        return ticket, Letter(email, "Your sign-in code", _SIGN_IN.format(code=code))

    def forgot(self, email: str) -> tuple[str, Letter | None]:
        known = self.store.account_by_email(email) is not None
        ticket, code = self.store.new_ticket("reset" if known else "none", email)
        letter = self._letter(email, _RESET, code)  # written for everyone, sent only if known
        return ticket, letter if known else None

    def resend(self, ticket: str) -> Letter | None:
        renewed = self.store.renew_code(ticket)
        if renewed is None:
            return None
        pending, code = renewed
        texts = {"register": _CONFIRM, "login": _SIGN_IN, "reset": _RESET}
        letter = self._letter(pending.email, texts.get(pending.purpose, ""), code)
        return letter if pending.purpose in texts else None

    def verify(self, ticket: str, code: str) -> tuple[str, Account]:
        """A right code for a sign-up or a sign-in. Returns the session token."""
        pending = self._use_code(ticket, code, ("register", "login"))
        account = pending and self._account(pending)
        if not account:
            event("code_refused")
            raise CodeRefused
        event("signed_in", account)
        return self.store.start_session(account.id), account

    def reset(self, ticket: str, code: str, password: str) -> Letter:
        found = self.store.find_ticket(ticket)
        check_new_password(password, found.email if found else "")  # before the code is used up
        hashed = self.passwords.hash(password)
        pending = self._use_code(ticket, code, ("reset",))
        if pending is None or not self.store.set_password(pending.email, hashed):
            event("code_refused")
            raise CodeRefused
        self.store.forget(_guesses(pending.email))  # they were about the old password
        event("password_reset")
        return Letter(pending.email, "Your password was changed", _CHANGED)

    def _use_code(self, ticket: str, code: str, purposes: tuple[Purpose, ...]) -> Pending | None:
        """A new ticket gives new tries, so the tries for an address are counted as well. Each
        kind counts alone: only someone with the password can use up the sign-in codes."""
        found = self.store.find_ticket(ticket)
        if found and not self.store.allow(
            f"codes:{found.purpose}:{found.email}", CODES_A_DAY, DAY_S
        ):
            raise TooMany("Too many codes were tried for this address today. Come back tomorrow.")
        return self.store.use_code(ticket, code, purposes)

    def _account(self, pending: Pending) -> Account | None:
        if pending.purpose == "register" and pending.password:
            return self.store.add_account(pending.email, pending.password)
        return self.store.account_by_email(pending.email)

    # Sessions and limits

    def account_for(self, token: str) -> Account | None:
        return self.store.account_for(token) if token else None

    def slow_down(self, what: str, ip: str, limit: int) -> None:
        if not self.store.allow(f"{what}:{ip}", limit, QUARTER_HOUR_S):
            raise TooMany("Too many tries from your network. Wait 15 minutes and try again.")

    def spend(self, account: Account, what: Paid) -> None:
        """Counts one piece of work, or says that this person's share is used up."""
        if account.is_admin:  # the spending limit still holds
            return
        for limit, window in PER_PERSON[what]:
            if not self.store.allow(f"{what}:{window}:{account.id}", limit, window):
                when = "day. Come back tomorrow." if window == DAY_S else "minute. Wait a little."
                raise TooMany(f"You can send {limit} {_PLURAL[what]} a {when}")

    # Mail

    def deliver(self, letter: Letter | None) -> None:
        """Runs after the reply. A letter that fails is logged, and a new code can be sent."""
        if letter is None:
            return
        try:
            self.mailer.send(letter.to, letter.subject, letter.text)
        except (OSError, smtplib.SMTPException, ValueError) as err:
            log.error("a letter could not be sent: %s", type(err).__name__)

    def _letter(self, email: str, text: str, code: str = "") -> Letter | None:
        """None if this address got enough mail already. Nobody can use us to flood it."""
        if not self.store.allow(f"mail:{email}", 5, HOUR_S):
            return None
        subject = "Your code" if code else "You already have an account"
        return Letter(email, subject, text.format(code=code, url=self.settings.app_url))


def open_access() -> Access:
    """From the environment. Raises SettingsError if the server must not start like this."""
    settings = read_settings(os.environ)
    if settings.is_local:
        log.warning(
            "sign-in is set up for this computer only: a captcha that lets robots in unless you"
            " set your own keys, and codes in data/outbox without a mail server. A server that"
            " others can reach needs APP_URL."
        )
    mailer = SmtpMailer(settings.smtp) if settings.smtp else LocalOutbox()
    captcha = Turnstile(settings.turnstile_secret, settings.host)
    return Access(settings, AccountStore(), captcha, mailer)


def _guesses(email: str) -> str:
    return f"guesses:{email}"


def event(name: str, account: Account | None = None) -> None:
    """A security event. Never an address, a password or a code."""
    log.info("%s account=%s", name, account.id if account else "none")


_FOOT = "\n\nThe code works for 10 minutes. We will never ask you for it."
_CONFIRM = (
    "Welcome to Contract Intelligence.\n\nYour code is {code}\n\nType it on the page where you"
    " signed up. If that was not you, ignore this letter and no account is made." + _FOOT
)
_SIGN_IN = (
    "Your sign-in code is {code}\n\nIf you are not signing in right now, someone knows your"
    " password. Do not share the code, and reset your password." + _FOOT
)
_RESET = (
    "Your code to choose a new password is {code}\n\nIf you did not ask for this, ignore this"
    " letter and your password stays as it is." + _FOOT
)
_ALREADY_HERE = (
    "Someone tried to sign up with this address, and it already has an account.\n\nIf that was"
    " you, sign in at {url} or choose a new password there. If not, there is nothing to do."
)
_CHANGED = (
    "Your password was changed, and every device was signed out.\n\nIf that was not you, choose"
    " a new password right away."
)

"""An app with accounts for tests: no network, and mail that lands in a list."""

import re
import tempfile
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from contract_intel.accounts.access import Access
from contract_intel.accounts.settings import Settings
from contract_intel.accounts.store import Account, AccountStore, Role
from contract_intel.api.app import create_app

PASSWORD = "a long enough phrase"


class Outbox:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []

    def send(self, to: str, subject: str, text: str) -> None:
        self.sent.append((to, subject, text))

    @property
    def code(self) -> str:
        found = re.search(r"\b\d{6}\b", self.sent[-1][2])
        assert found, self.sent[-1]
        return found[0]


class FakeCaptcha:
    def check(self, token: str, ip: str, action: str) -> bool:
        return token == "person"


def make_access(settings: Settings | None = None, path: Path | None = None) -> Access:
    path = path or Path(tempfile.mkdtemp()) / "accounts.sqlite"
    return Access(settings or Settings(), AccountStore(path), FakeCaptcha(), Outbox())


def add_account(access: Access, email: str = "ada@example.com", role: Role = "member") -> Account:
    account = access.store.add_account(email, access.passwords.hash(PASSWORD))
    assert account is not None
    if role != "member":
        access.store.set_role(email, role)
    found = access.store.account_by_email(email)
    assert found is not None
    return found


def signed_in(
    role: Role = "admin", access: Access | None = None, email: str = "ada@example.com",
    raise_server_exceptions: bool = True, **options: Any,
) -> TestClient:  # fmt: skip
    """A client for `create_app(**options)` that already has a session."""
    access = access or make_access()
    account = access.store.account_by_email(email) or add_account(access, email, role)
    client = TestClient(
        create_app(access=access, **options), raise_server_exceptions=raise_server_exceptions
    )
    client.cookies.set(access.settings.cookie, access.store.start_session(account.id))
    return client

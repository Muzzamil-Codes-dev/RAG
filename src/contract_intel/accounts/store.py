"""Accounts, sessions, codes and limits in one SQLite file.

Tokens, tickets and codes are stored only as hashes. Whatever must not happen twice (using a
code, counting a try) happens inside one write transaction.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import time
import uuid
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

ACCOUNTS = Path("data/accounts.sqlite")
WAIT_S = 5.0
CODE_LIFE_S, CODE_TRIES = 600, 5
SESSION_LIFE_S, SESSION_IDLE_S = 7 * 24 * 3600, 24 * 3600
SEEN_EVERY_S = 60  # a session is not written on every request
DAY_S = 24 * 3600

Role = Literal["member", "admin"]
# "none" is a ticket that can never work. It hides whether an address has an account.
Purpose = Literal["register", "login", "reset", "none"]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, password TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'member' CHECK (role IN ('member', 'admin')),
    disabled INTEGER NOT NULL DEFAULT 0, created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY, account_id TEXT NOT NULL REFERENCES accounts (id) ON DELETE CASCADE,
    created_at REAL NOT NULL, seen_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS sessions_by_account ON sessions (account_id);
CREATE TABLE IF NOT EXISTS codes (
    ticket TEXT PRIMARY KEY, purpose TEXT NOT NULL, email TEXT NOT NULL, password TEXT,
    code TEXT NOT NULL, tries INTEGER NOT NULL DEFAULT 0, expires_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS hits (key TEXT NOT NULL, at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS hits_by_key ON hits (key, at);
CREATE INDEX IF NOT EXISTS hits_by_time ON hits (at);
"""


@dataclass(frozen=True)
class Account:
    id: str
    email: str
    role: Role

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


@dataclass(frozen=True)
class Pending:
    """What a ticket and its code are for."""

    purpose: Purpose
    email: str
    password: str | None


class AccountStore:
    """Each call opens its own connection, so any thread may use it."""

    def __init__(self, path: Path = ACCOUNTS) -> None:
        self.path = path
        self._ready = False

    def now(self) -> float:
        return time.time()

    # Accounts

    def add_account(self, email: str, password_hash: str) -> Account | None:
        """None if the address already has an account."""
        with self._write() as db:
            added = db.execute(
                "INSERT INTO accounts (id, email, password, created_at) VALUES (?, ?, ?, ?)"
                " ON CONFLICT (email) DO NOTHING",
                (uuid.uuid4().hex, email, password_hash, self.now()),
            )
        return self.account_by_email(email) if added.rowcount else None

    def account_by_email(self, email: str) -> Account | None:
        """Only accounts that may sign in."""
        with self._read() as db:
            row = db.execute(
                "SELECT id, email, role FROM accounts WHERE email = ? AND NOT disabled", (email,)
            ).fetchone()
        return Account(*row) if row else None

    def has_account(self, email: str) -> bool:
        with self._read() as db:
            return bool(db.execute("SELECT 1 FROM accounts WHERE email = ?", (email,)).fetchone())

    def password_of(self, email: str) -> str | None:
        with self._read() as db:
            row = db.execute(
                "SELECT password FROM accounts WHERE email = ? AND NOT disabled", (email,)
            ).fetchone()
        return str(row[0]) if row else None

    def set_password(self, email: str, password_hash: str) -> bool:
        """Also ends every session and spoils every code that is still out."""
        with self._write() as db:
            changed = db.execute(
                "UPDATE accounts SET password = ? WHERE email = ? AND NOT disabled",
                (password_hash, email),
            )
            _end_sessions(db, email)
            db.execute("DELETE FROM codes WHERE email = ?", (email,))
        return bool(changed.rowcount)

    def set_role(self, email: str, role: Role) -> bool:
        with self._write() as db:
            done = db.execute("UPDATE accounts SET role = ? WHERE email = ?", (role, email))
        return bool(done.rowcount)

    def set_disabled(self, email: str, disabled: bool) -> bool:
        with self._write() as db:
            done = db.execute("UPDATE accounts SET disabled = ? WHERE email = ?", (disabled, email))
            _end_sessions(db, email)
            db.execute("DELETE FROM codes WHERE email = ?", (email,))
        return bool(done.rowcount)

    # Codes

    def new_ticket(
        self, purpose: Purpose, email: str, password_hash: str | None = None
    ) -> tuple[str, str]:
        """A secret ticket for the browser, and the code to send by mail."""
        ticket, code, now = secrets.token_urlsafe(32), _new_code(), self.now()
        with self._write() as db:
            db.execute("DELETE FROM codes WHERE expires_at < ?", (now,))
            db.execute(
                "INSERT INTO codes (ticket, purpose, email, password, code, expires_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (_hash(ticket), purpose, email, password_hash, _hash(ticket + code),
                 now + CODE_LIFE_S),
            )  # fmt: skip
        return ticket, code

    def renew_code(self, ticket: str) -> tuple[Pending, str] | None:
        """A new code for the same ticket. The tries already used still count."""
        code, now = _new_code(), self.now()
        with self._write() as db:
            row = db.execute(
                "UPDATE codes SET code = ?, expires_at = ?"
                " WHERE ticket = ? AND expires_at >= ? AND tries < ?"
                " RETURNING purpose, email, password",
                (_hash(ticket + code), now + CODE_LIFE_S, _hash(ticket), now, CODE_TRIES),
            ).fetchone()
        return (Pending(*row), code) if row else None

    def find_ticket(self, ticket: str) -> Pending | None:
        """What a ticket is for, while it still has tries. The code is not checked."""
        with self._read() as db:
            row = db.execute(
                "SELECT purpose, email, password FROM codes"
                " WHERE ticket = ? AND expires_at >= ? AND tries < ?",
                (_hash(ticket), self.now(), CODE_TRIES),
            ).fetchone()
        return Pending(*row) if row else None

    def use_code(self, ticket: str, code: str, purposes: tuple[Purpose, ...]) -> Pending | None:
        """What the code was for, once. Every call counts as a try."""
        with self._write() as db:
            row = db.execute(
                "UPDATE codes SET tries = tries + 1"
                " WHERE ticket = ? AND expires_at >= ? AND tries < ?"
                " RETURNING code, purpose, email, password",
                (_hash(ticket), self.now(), CODE_TRIES),
            ).fetchone()
            if row is None or row[1] not in purposes:
                return None
            if not hmac.compare_digest(row[0], _hash(ticket + code)):
                return None
            db.execute("DELETE FROM codes WHERE ticket = ?", (_hash(ticket),))
        return Pending(*row[1:])

    # Sessions

    def start_session(self, account_id: str) -> str:
        token, now = secrets.token_urlsafe(32), self.now()
        with self._write() as db:
            db.execute(
                "DELETE FROM sessions WHERE created_at < ? OR seen_at < ?",
                (now - SESSION_LIFE_S, now - SESSION_IDLE_S),
            )
            db.execute(
                "INSERT INTO sessions VALUES (?, ?, ?, ?)", (_hash(token), account_id, now, now)
            )
        return token

    def account_for(self, token: str) -> Account | None:
        now = self.now()
        with self._read() as db:
            row = db.execute(
                "SELECT a.id, a.email, a.role, s.seen_at FROM sessions s"
                " JOIN accounts a ON a.id = s.account_id"
                " WHERE s.token = ? AND s.created_at >= ? AND s.seen_at >= ? AND NOT a.disabled",
                (_hash(token), now - SESSION_LIFE_S, now - SESSION_IDLE_S),
            ).fetchone()
        if row is None:
            return None
        if now - row[3] > SEEN_EVERY_S:
            with self._write() as db:
                db.execute("UPDATE sessions SET seen_at = ? WHERE token = ?", (now, _hash(token)))
        return Account(*row[:3])

    def end_session(self, token: str) -> None:
        with self._write() as db:
            db.execute("DELETE FROM sessions WHERE token = ?", (_hash(token),))

    def end_all_sessions(self, email: str) -> None:
        with self._write() as db:
            _end_sessions(db, email)

    # Limits

    def allow(self, key: str, limit: int, window_s: float) -> bool:
        """Counts this one if there is still room for it."""
        now, hashed = self.now(), _hash(key)
        with self._write() as db:
            db.execute("DELETE FROM hits WHERE at < ?", (now - DAY_S,))
            used = db.execute(
                "SELECT count(*) FROM hits WHERE key = ? AND at > ?", (hashed, now - window_s)
            ).fetchone()[0]
            if used >= limit:
                return False
            db.execute("INSERT INTO hits VALUES (?, ?)", (hashed, now))
        return True

    def forget(self, key: str) -> None:
        with self._write() as db:
            db.execute("DELETE FROM hits WHERE key = ?", (_hash(key),))

    # The file

    @contextmanager
    def _read(self) -> Iterator[sqlite3.Connection]:
        db = self._open()
        try:
            yield db
        finally:
            db.close()

    @contextmanager
    def _write(self) -> Iterator[sqlite3.Connection]:
        """Takes the write lock first, so what is read stays true until it is written."""
        with self._read() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
            except BaseException:
                db.execute("ROLLBACK")
                raise
            db.execute("COMMIT")

    def _open(self) -> sqlite3.Connection:
        if not self._ready or not self.path.exists():
            self._set_up()
        db = self._connect()
        try:
            db.execute("PRAGMA foreign_keys = ON")
        except sqlite3.Error:
            db.close()
            raise
        return db

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=WAIT_S, isolation_level=None)

    def _set_up(self) -> None:
        """Makes the file and its tables if they are not there. Many may do this at the same
        moment: SQLite's write lock lets one in at a time, and the others find it done."""
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            os.close(os.open(self.path, os.O_CREAT | os.O_WRONLY, 0o600))
        except OSError as err:  # a full or read-only disk: one kind of error for the callers
            raise sqlite3.OperationalError("the accounts file cannot be made") from err
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            for statement in _SCHEMA.split(";"):  # executescript would let go of the lock
                db.execute(statement)
            db.execute("COMMIT")
        self._ready = True


def _end_sessions(db: sqlite3.Connection, email: str) -> None:
    db.execute(
        "DELETE FROM sessions WHERE account_id IN (SELECT id FROM accounts WHERE email = ?)",
        (email,),
    )


def _new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def _hash(secret: str) -> str:
    """Tokens and tickets are long and random, so a fast hash is enough. A code is short, but
    it is hashed together with its ticket."""
    return hashlib.sha256(secret.encode("utf-8", "surrogatepass")).hexdigest()

"""Storing and checking passwords, with scrypt from the standard library."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import threading

MIN_LENGTH, MAX_LENGTH = 12, 128
N, R, P = 2**15, 8, 3  # one of the settings OWASP recommends: 32 MB and about 0.2 s a try
AT_ONCE = 4  # so that many sign-ins at the same moment cannot use up the memory
COMMON = (
    "password", "123456", "qwerty", "letmein", "welcome", "iloveyou", "admin", "abc123",
    "contract", "football", "monkey", "dragon", "111111", "000000",
)  # fmt: skip


class PasswordProblem(ValueError):
    """The message is safe to show."""


def check_new_password(password: str, email: str) -> None:
    if len(password) < MIN_LENGTH:
        raise PasswordProblem(f"Use at least {MIN_LENGTH} characters. A short sentence works well.")
    if len(password) > MAX_LENGTH:
        raise PasswordProblem(f"Use at most {MAX_LENGTH} characters.")
    low = password.lower()
    if low == email or low == email.split("@")[0]:
        raise PasswordProblem("Your password cannot be your email address.")
    rest = low
    for word in COMMON:
        rest = rest.replace(word, "")
    if len(set(low)) < 5 or low in "01234567890123456789" * 7 or len(rest) < 4:
        raise PasswordProblem("That password is easy to guess. Try a short sentence.")


class Passwords:
    def __init__(self) -> None:
        self._turn = threading.BoundedSemaphore(AT_ONCE)
        self._nobody = self.hash("no account has this password")

    def hash(self, password: str) -> str:
        salt = os.urandom(16)
        return f"scrypt${_b64(salt)}${_b64(self._derive(password, salt))}"

    def matches(self, password: str, stored: str | None) -> bool:
        """Takes the same time without a stored password, so that time says nothing."""
        try:
            kind, salt, key = (stored or self._nobody).split("$")
            right = kind == "scrypt" and hmac.compare_digest(
                self._derive(password, base64.b64decode(salt)), base64.b64decode(key)
            )
        except ValueError:
            return False
        return right and stored is not None

    def _derive(self, password: str, salt: bytes) -> bytes:
        with self._turn:
            return hashlib.scrypt(
                password.encode("utf-8", "surrogatepass"),
                salt=salt, n=N, r=R, p=P, maxmem=64 * 1024 * 1024, dklen=32,
            )  # fmt: skip


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode()

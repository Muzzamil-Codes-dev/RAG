"""Settings for sign-in, read from the environment.

On your own machine everything has a default. A server with a public address must have HTTPS,
its own captcha keys and a mail server, and must not trust every proxy, or it refuses to start.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import SplitResult, urlsplit

from contract_intel.accounts.captcha import TEST_SECRET, TEST_SITE_KEY

LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "testserver"})
MAX_EMAIL = 254
_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_EMAIL = re.compile(rf"[a-z0-9!#$%&'*+/=?^_`{{|}}~.-]{{1,64}}@(?:{_LABEL}\.)+(?!\d+$){_LABEL}")


class SettingsError(ValueError):
    """The server must not start like this."""


@dataclass(frozen=True)
class Smtp:
    host: str
    port: int
    user: str
    password: str = field(repr=False)
    sender: str = ""


@dataclass(frozen=True)
class Settings:
    app_url: str = "http://localhost:8000"
    turnstile_site_key: str = TEST_SITE_KEY
    turnstile_secret: str = field(default=TEST_SECRET, repr=False)
    smtp: Smtp | None = None

    @property
    def host(self) -> str:
        return urlsplit(self.app_url).hostname or ""

    @property
    def is_local(self) -> bool:
        return self.host in LOCAL_HOSTS

    @property
    def secure(self) -> bool:
        return self.app_url.startswith("https://")

    @property
    def cookie(self) -> str:
        """Browsers accept a __Host- cookie only over HTTPS and only from this exact host."""
        return "__Host-session" if self.secure else "session"


def read_settings(env: Mapping[str, str]) -> Settings:
    def get(name: str) -> str:
        return env.get(name, "").strip()

    parts = urlsplit((get("APP_URL") or Settings.app_url).rstrip("/"))
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.path or parts.query:
        raise SettingsError("APP_URL must look like https://contracts.example.com")
    url = _origin(parts)
    names = ("TURNSTILE_SITE_KEY", "TURNSTILE_SECRET_KEY")
    mail_names = ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM")
    if parts.hostname not in LOCAL_HOSTS:
        if parts.scheme != "https":
            raise SettingsError("A public APP_URL must start with https://")
        if missing := [n for n in (*names, *mail_names) if not get(n)]:
            raise SettingsError(f"A public server also needs {', '.join(missing)}")
        if get("TURNSTILE_SITE_KEY") == TEST_SITE_KEY or get("TURNSTILE_SECRET_KEY") == TEST_SECRET:
            raise SettingsError("A public server cannot use a test key: it lets every robot in")
        # uvicorn reads this one itself. Trusting everyone lets a visitor make up an address.
        trusted = [t.strip() for t in get("FORWARDED_ALLOW_IPS").split(",")]
        if any(t == "*" or t.endswith("/0") for t in trusted):
            raise SettingsError("FORWARDED_ALLOW_IPS must name your own proxy, not everyone")
    if bool(get(names[0])) != bool(get(names[1])):
        raise SettingsError("Set both TURNSTILE_SITE_KEY and TURNSTILE_SECRET_KEY, or neither")
    smtp = None
    if get("SMTP_HOST"):
        if missing := [n for n in mail_names if not get(n)]:
            raise SettingsError(f"Sending mail also needs {', '.join(missing)}")
        port = get("SMTP_PORT") or "587"
        if not port.isdigit():
            raise SettingsError("SMTP_PORT must be a number")
        smtp = Smtp(
            get("SMTP_HOST"), int(port), get("SMTP_USER"), get("SMTP_PASSWORD"), get("SMTP_FROM")
        )
    return Settings(url, get(names[0]) or TEST_SITE_KEY, get(names[1]) or TEST_SECRET, smtp)


def _origin(parts: SplitResult) -> str:
    """The address the way a browser writes it, because the gate compares the two: lower case,
    and no port if it is the usual one."""
    try:
        port = parts.port
    except ValueError as err:
        raise SettingsError("APP_URL has a port that is not a number") from err
    host = parts.hostname or ""
    host = f"[{host}]" if ":" in host else host
    usual = {"https": 443, "http": 80}[parts.scheme]
    return f"{parts.scheme}://{host}" + (f":{port}" if port and port != usual else "")


def clean_email(text: str) -> str | None:
    """The address in one spelling, or None if it is not one we accept."""
    email = text.strip(" ").lower()
    if len(email) > MAX_EMAIL or ".." in email or not _EMAIL.fullmatch(email):
        return None
    return email

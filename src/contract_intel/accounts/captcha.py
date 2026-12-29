"""Cloudflare Turnstile: is this a person? The browser gets a token, and the server checks it."""

from __future__ import annotations

import json
import logging
import urllib.parse
import urllib.request
from typing import Any, Protocol

log = logging.getLogger(__name__)
VERIFY = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
WAIT_S = 5.0
# Cloudflare publishes these for local work. They say yes to everyone.
TEST_SITE_KEY = "1x00000000000000000000AA"
TEST_SECRET = "1x0000000000000000000000000000000AA"


class Captcha(Protocol):
    def check(self, token: str, ip: str, action: str) -> bool: ...


class Turnstile:
    def __init__(self, secret: str, host: str) -> None:
        self._secret, self._host = secret, host

    def check(self, token: str, ip: str, action: str) -> bool:
        """False when in doubt, so a captcha service that is down lets nobody in."""
        if not token or len(token) > 2048:
            return False
        try:
            reply = self._post({"secret": self._secret, "response": token, "remoteip": ip})
        except (OSError, ValueError) as err:
            log.warning("captcha could not be checked: %s", type(err).__name__)
            return False
        if reply.get("success") is not True:
            return False
        if self._secret == TEST_SECRET:  # its replies name a made-up site
            return True
        # A token from another site, or from another form here, does not count.
        return reply.get("hostname") == self._host and reply.get("action") == action

    def _post(self, fields: dict[str, str]) -> dict[str, Any]:
        body = urllib.parse.urlencode(fields).encode()
        with urllib.request.urlopen(VERIFY, body, timeout=WAIT_S) as response:
            reply = json.loads(response.read(16_384))
        return reply if isinstance(reply, dict) else {}

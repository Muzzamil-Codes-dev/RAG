"""Sending the codes. Without a mail server, letters are written to a local folder."""

from __future__ import annotations

import os
import smtplib
import ssl
import time
from email.message import EmailMessage
from pathlib import Path
from typing import Protocol

from contract_intel.accounts.settings import Smtp

OUTBOX = Path("data/outbox")
WAIT_S = 10.0


class Mailer(Protocol):
    def send(self, to: str, subject: str, text: str) -> None: ...


def _message(sender: str, to: str, subject: str, text: str) -> EmailMessage:
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = sender, to, subject
    message.set_content(text)
    return message


class SmtpMailer:
    """Always encrypted, and the certificate is checked: port 465 from the start, others by
    STARTTLS."""

    def __init__(self, smtp: Smtp) -> None:
        self._smtp = smtp

    def send(self, to: str, subject: str, text: str) -> None:
        s, tls = self._smtp, ssl.create_default_context()
        server: smtplib.SMTP
        if s.port == 465:
            server = smtplib.SMTP_SSL(s.host, s.port, timeout=WAIT_S, context=tls)
        else:
            server = smtplib.SMTP(s.host, s.port, timeout=WAIT_S)
        with server:
            if s.port != 465:
                server.starttls(context=tls)
            server.login(s.user, s.password)
            server.send_message(_message(s.sender, to, subject, text))


class LocalOutbox:
    """For your own machine. Each letter is a file that only you can read."""

    def __init__(self, folder: Path = OUTBOX) -> None:
        self._folder = folder

    def send(self, to: str, subject: str, text: str) -> None:
        self._folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        path = self._folder / f"{time.time_ns()}.txt"
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
            f.write(f"To: {to}\nSubject: {subject}\n\n{text}\n")

"""PDF in, Word file out, over HTTP with a scripted model."""

import json
import logging
from collections.abc import Iterator
from typing import Any
from urllib.parse import unquote

import pytest
from fastapi.testclient import TestClient

from contract_intel.agent.budget import BudgetExceeded, Price
from contract_intel.api.app import create_app
from contract_intel.providers.base import ProviderError
from contract_intel.serving.services import Services
from contract_intel.summary.summariser import Summariser
from tests.agent_fakes import CORPUS, Replies, register, retrieve
from tests.integration.test_documents_api import LINES, make_pdf
from tests.unit.test_summary import item, reply, words_of

PDF = make_pdf(LINES)
GOOD = reply(
    title="Service agreement", overview="A service agreement.",
    key_facts=[item("1 March 2026", "starts on 1 March 2026", label="Start")],
    main_points=[item("Invoices are due in 30 days.", "within thirty (30) days of receipt")],
    watch=[],
)  # fmt: skip


@pytest.fixture
def model() -> Replies:
    return Replies(GOOD)


@pytest.fixture
def client(model: Replies) -> Iterator[TestClient]:
    services = Services(
        corpus=CORPUS, retrieve=retrieve, generator=Replies(), system_prompt="",
        register=register(), portfolio_prompt="",
        summariser=Summariser(model, Price(2.0, 8.0), 0.25),
    )  # fmt: skip
    with TestClient(create_app(services=services)) as c:
        yield c


def send(client: TestClient, path: str = "", data: bytes = PDF, **headers: str) -> Any:
    files = {"file": ("../Été & deal.pdf", data, "application/pdf")}
    return client.post(f"/summaries{path}", files=files, headers=headers)


def test_the_cost_is_shown_before_anything_is_spent(client: TestClient, model: Replies) -> None:
    body = send(client, "/estimate").json()
    assert body["pages"] == 1 and 0.01 < body["cost_usd"] < 0.02 and not model.prompts


def test_a_pdf_comes_back_as_a_word_file(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="contract_intel.request"):
        response = send(client)
    assert response.status_code == 200 and response.content.startswith(b"PK")
    assert "wordprocessingml" in response.headers["content-type"]
    assert unquote(response.headers["content-disposition"]).endswith("''Été & deal summary.docx")
    assert response.headers["x-left-out"] == "0"
    text = words_of(response.content)
    assert "Invoices are due in 30 days." in text and "1 March 2026" in text
    [line] = [r.getMessage() for r in caplog.records if r.name == "contract_intel.request"]
    assert json.loads(line)["event"] == "summary" and "nvoice" not in line and "deal" not in line


@pytest.mark.parametrize("path", ["", "/estimate"])
def test_files_that_cannot_be_summarised_are_refused(
    client: TestClient, model: Replies, path: str
) -> None:
    for data, message in ((b"hello", "not a PDF"), (make_pdf([]), "no text layer")):
        response = send(client, path, data)
        assert response.status_code == 422 and message in response.json()["detail"]
    assert send(client, path, origin="https://evil.example").status_code == 403
    assert not model.prompts


@pytest.mark.parametrize(
    ("failure", "status"),
    [
        (BudgetExceeded("x"), 402),
        (ProviderError("APIConnectionError"), 502),
        (reply(main_points=[]), 502),
    ],
)
def test_failures_are_explained(
    client: TestClient, model: Replies, failure: Any, status: int
) -> None:
    model.replies = [failure]
    response = send(client)
    assert response.status_code == status and response.json()["detail"]

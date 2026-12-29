"""Upload, page images and highlights, on PDFs made by the test."""

from pathlib import Path
from typing import Any

import pymupdf
import pytest
from fastapi.testclient import TestClient

from contract_intel.documents.library import ContractLibrary
from contract_intel.serving.services import Services
from tests.accounts_fakes import signed_in
from tests.agent_fakes import Replies, register

LINES = [
    "SERVICE AGREEMENT",
    "1. Term. This Agreement starts on 1 March 2026 and lasts two years.",
    "2. Fees. The Customer pays each invoice within thirty (30) days of receipt.",
    "3. Termination. Either party may end this Agreement on ninety (90) days notice.",
    "4. Governing Law. The laws of England apply to this Agreement.",
]


def make_pdf(lines: list[str] = LINES, password: str = "") -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    for i, line in enumerate(lines):
        page.insert_text((60, 80 + i * 30), line, fontsize=10)
    options: dict[str, Any] = (
        {"encryption": pymupdf.PDF_ENCRYPT_AES_256, "user_pw": password} if password else {}
    )
    return bytes(doc.tobytes(**options))


@pytest.fixture
def library(tmp_path: Path) -> ContractLibrary:
    return new_library(tmp_path)


def new_library(folder: Path) -> ContractLibrary:
    def index(contract: Any) -> Any:
        return lambda query, k, cid: [("own index", 1.0)]

    return ContractLibrary({}, lambda q, k, c: [("base index", 1.0)], {}, folder, index)


@pytest.fixture
def client(library: ContractLibrary) -> TestClient:
    services = Services(
        corpus=library.corpus, retrieve=library.retrieve, generator=Replies(), system_prompt="",
        register=register(), portfolio_prompt="", library=library,
    )  # fmt: skip
    with signed_in(services=services) as c:
        yield c


def upload(client: TestClient, data: bytes, name: str = "deal.pdf", **headers: str) -> Any:
    return client.post(
        "/contracts", files={"file": (name, data, "application/pdf")}, headers=headers
    )


def test_an_upload_can_be_listed_viewed_and_highlighted(client: TestClient) -> None:
    created = upload(client, make_pdf(), "../../My deal.pdf")
    assert created.status_code == 201
    info = created.json()
    assert (info["contract_id"], info["title"], info["uploaded"]) == ("U001", "My deal", True)
    assert [c["contract_id"] for c in client.get("/contracts").json()] == ["U001"]
    page = client.get("/contracts/U001/pages/1")
    assert page.headers["content-type"] == "image/png" and page.content.startswith(b"\x89PNG")
    # In the body and not in the address, because addresses are logged.
    wanted = {"clause_id": "U001:3", "quote": "ninety (90) days notice"}
    [hit] = client.post("/contracts/U001/highlights", json=wanted).json()
    x0, y0, x1, y1 = hit["rects"][0]
    assert hit["page"] == 1 and 0 < x0 < x1 < 1 and 0 < y0 < y1 < 1


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"hello", "not a PDF"),
        (b"%PDF-1.7 broken", "damaged"),
        (make_pdf([]), "no text layer"),
        (make_pdf(["Just one line."]), "No clauses"),
        (make_pdf(password="secret"), "password"),
    ],
)
def test_unusable_files_are_refused_and_leave_nothing_behind(
    client: TestClient, library: ContractLibrary, tmp_path: Path, data: bytes, message: str
) -> None:
    response = upload(client, data)
    assert response.status_code == 422 and message in response.json()["detail"]
    assert not list(tmp_path.iterdir()) and not library.entries


def test_a_file_over_the_limit_is_refused(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("contract_intel.documents.library.MAX_UPLOAD_BYTES", 100)
    assert "larger" in upload(client, make_pdf()).json()["detail"]


def test_another_website_cannot_upload_or_rebind(client: TestClient) -> None:
    assert upload(client, make_pdf(), origin="https://evil.example").status_code == 403
    assert client.get("/health", headers={"host": "evil.example"}).status_code == 400
    assert upload(client, make_pdf(), origin="http://localhost:5173").status_code == 201


def test_an_id_is_not_used_again_while_the_server_still_has_it(library: ContractLibrary) -> None:
    """Someone removed the file by hand. Its text is still loaded, and may be in use."""
    first = library.add_upload(make_pdf(), "a.pdf", "ada")
    first.pdf.unlink()
    assert library.add_upload(make_pdf(), "b.pdf", "eve").contract_id == "U002"
    assert library.entries["U001"].owner == "ada"


def test_uploads_use_their_own_index_and_survive_a_restart(
    library: ContractLibrary, tmp_path: Path
) -> None:
    library.add_upload(make_pdf(), "a.pdf")
    assert library.retrieve("q", 1, "U001")[0][0] == "own index"
    assert library.retrieve("q", 1, "C001")[0][0] == "base index"
    (tmp_path / "U007.pdf").write_bytes(b"not a pdf any more")
    again = new_library(tmp_path)
    assert again.restore_uploads() == ["U007.pdf"]
    assert again.entries["U001"].title == "a"
    assert again.add_upload(make_pdf(), "b.pdf").contract_id == "U008"


def test_missing_things_are_404(client: TestClient) -> None:
    upload(client, make_pdf())
    for path in ("C999/pages/1", "U001/pages/9", "U001/clauses/U001:99"):
        assert client.get(f"/contracts/{path}").status_code == 404

"""GET /release-check serves the saved result, with or without loaded contracts."""

import json
from pathlib import Path

import pytest

from contract_intel.api import evaluation
from contract_intel.evaluation import release
from contract_intel.serving.services import Services
from tests.accounts_fakes import signed_in


def _no_services() -> Services:
    raise FileNotFoundError("data")


def test_it_serves_the_saved_result_unchanged_without_data() -> None:
    assert evaluation.RELEASE_CHECK == release.RESULT
    with signed_in(loader=_no_services) as c:
        response = c.get("/release-check")
    assert response.status_code == 200
    assert response.json() == json.loads(release.RESULT.read_text(encoding="utf-8"))


@pytest.mark.parametrize("content", [None, "{", '{"verdict": "ship"}'])
def test_a_missing_or_damaged_file_is_a_plain_503(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str | None
) -> None:
    path = tmp_path / "release_check.json"
    if content is not None:
        path.write_text(content)
    monkeypatch.setattr(evaluation, "RELEASE_CHECK", path)
    with signed_in(loader=_no_services) as c:
        response = c.get("/release-check")
    assert response.status_code == 503
    assert response.json() == {"detail": "The saved release check could not be read."}

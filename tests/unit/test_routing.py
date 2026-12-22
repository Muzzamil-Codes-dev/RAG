import pytest

from contract_intel.serving.routing import route_for


def test_route_is_decided_by_the_number_of_contracts_in_the_request() -> None:
    assert route_for([]) == "portfolio"
    assert route_for(["C001"]) == "single"
    assert route_for(["C001", "C002"]) == "comparison"


@pytest.mark.parametrize("ids", [["C001", "C002", "C003"], ["C001", "C001"]])
def test_more_than_two_or_a_repeated_contract_is_rejected(ids: list[str]) -> None:
    with pytest.raises(ValueError):
        route_for(ids)

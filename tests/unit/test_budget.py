from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from contract_intel.agent.budget import BudgetExceeded, MeteredProvider, Price, SpendLedger
from contract_intel.providers.base import ProviderTimeout
from tests.agent_fakes import Replies


def test_a_call_whose_worst_case_passes_the_limit_is_refused() -> None:
    ledger = SpendLedger(1.0)
    ledger.reserve(0.6, "a").settle(0.5)
    with pytest.raises(BudgetExceeded):
        ledger.reserve(0.51, "b")
    ledger.reserve(0.5, "c")


def test_open_reservations_count_until_they_close() -> None:
    ledger = SpendLedger(1.0)
    first = ledger.reserve(0.9, "a")
    with pytest.raises(BudgetExceeded):
        ledger.reserve(0.2, "b")
    first.release()
    first.settle(5.0)  # already closed: no effect
    assert ledger.spent_usd == 0.0


def test_spend_survives_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "spend.jsonl"
    SpendLedger(1.0, path).reserve(0.5, "a").settle(0.4)
    again = SpendLedger(1.0, path)
    assert again.spent_usd == pytest.approx(0.4)
    with pytest.raises(BudgetExceeded):
        again.reserve(0.7, "b")


def test_concurrent_calls_cannot_pass_the_limit_together(tmp_path: Path) -> None:
    ledger = SpendLedger(1.0, tmp_path / "spend.jsonl")

    def spend(_: int) -> bool:
        try:
            ledger.reserve(0.1, "x").settle(0.1)
        except BudgetExceeded:
            return False
        return True

    with ThreadPoolExecutor(8) as pool:
        done = sum(pool.map(spend, range(40)))
    assert done in (9, 10) and ledger.spent_usd <= 1.0 + 1e-9


def test_cached_input_is_cheaper_and_a_missing_cached_price_is_not_free() -> None:
    assert Price(2.0, 8.0, 0.5).cost(1_000_000, 0, 1_000_000) == pytest.approx(0.5)
    assert Price(2.0, 8.0).cost(1_000_000, 0, 1_000_000) == pytest.approx(2.0)


def test_metered_provider_charges_success_and_releases_failure() -> None:
    ledger = SpendLedger(1.0)
    provider = MeteredProvider(Replies({}, RuntimeError("down")), ledger, Price(2, 8), "t")
    provider.generate_structured("s", "p", {}, 100)
    with pytest.raises(RuntimeError):
        provider.generate_structured("s", "p", {}, 100)
    assert ledger.spent_usd == pytest.approx(0.001)
    ledger.reserve(0.999, "everything left is available again")


def test_a_timed_out_call_is_charged_in_full_because_it_may_be_billed() -> None:
    ledger, price = SpendLedger(1.0), Price(2, 8)
    provider = MeteredProvider(Replies(ProviderTimeout("APITimeoutError")), ledger, price, "t")
    with pytest.raises(ProviderTimeout):
        provider.generate_structured("s", "p", {}, 100)
    assert ledger.spent_usd == pytest.approx(price.worst_case(len("sp{}"), 100))

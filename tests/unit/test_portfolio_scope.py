import pytest


@pytest.mark.skip(reason="TODO: register scoring is not built yet (docs/LIMITATIONS.md section 8)")
def test_test_split_portfolio_questions_use_holdout_only_register() -> None:
    """Portfolio questions in the test split (e.g. Q134) must be scored against a register
    restricted to the hold-out contracts (C007, C011, C015, C022, C024), never the full
    register. Implement with the portfolio evaluator and assert that a test-split portfolio
    query sees exactly the hold-out contract IDs."""

"""Failures of the paid model, as a status code and a message for the user."""

from __future__ import annotations

from contract_intel.agent.budget import BudgetExceeded
from contract_intel.providers.base import ProviderError


def explain(err: Exception) -> tuple[int, str]:
    if isinstance(err, BudgetExceeded):
        return 402, "The spending limit is reached. Raise budget.limit_usd in A2.yaml to go on."
    if isinstance(err, ProviderError):
        return 502, f"The model provider failed ({err}). Check the API key and credit."
    return 500, "Something went wrong while answering. The server log has the details."

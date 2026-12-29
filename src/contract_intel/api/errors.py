"""Failures of the paid model, as a status code and a message for the user."""

from __future__ import annotations

from contract_intel.agent.budget import BudgetExceeded
from contract_intel.providers.base import ProviderError


def explain(err: Exception) -> tuple[int, str]:
    if isinstance(err, BudgetExceeded):
        return 402, "The app has used up its spending limit, so it cannot answer right now."
    if isinstance(err, ProviderError):
        return 502, "The model provider did not answer. Try again in a moment."
    return 500, "Something went wrong while answering. The server log has the details."

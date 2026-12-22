"""Spend effort only where the first answer is weak: answer, verify, and only then research.

The rules were fixed before any paid run (docs/superpowers/specs/2026-12-22-agentic-rag-design.md):

- a first answer the verifier accepts is returned as it is;
- a first answer it rejects is withdrawn. The stream may show a first answer while it is being
  checked, marked as unchecked (docs/superpowers/specs/2026-12-22-early-answer-design.md);
- an agent answer it rejects is never shown;
- if the agent cannot finish, the system abstains;
- if the verifier itself cannot run, the first answer is returned, marked unverified.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from contract_intel.agent.budget import BudgetExceeded
from contract_intel.agent.events import Emit, StepEvent, ignore
from contract_intel.agent.researcher import Research, Researcher
from contract_intel.agent.toolbox import ContractToolbox
from contract_intel.agent.verifier import Verdict, Verifier, VerifierError
from contract_intel.generation.context import EvidenceUnit
from contract_intel.providers.base import ProviderError

log = logging.getLogger(__name__)
ABSTAIN = "insufficient_evidence"
MAX_VERIFIER_UNITS = 14
NOT_EXHAUSTIVE = (
    "Found by searching the contracts, not by reviewing every one, so other contracts may qualify."
)


OUTAGES = {
    "api_error": "The model provider failed before the search was finished.",
    "spending_limit": "The spending limit was reached before the search was finished.",
}
Path = Literal[
    "accepted",  # the first answer passed the check
    "unverified",  # the first answer, because the check could not run
    "agent_answered",
    "agent_abstained",
    "agent_rejected",  # the agent's answer failed the check, so it is withheld
    "agent_stopped",  # the agent ran out of turns or money, or failed
]


@dataclass
class Outcome:
    final: dict[str, Any]
    path: Path
    first_verdict: Verdict | None = None
    agent_verdict: Verdict | None = None
    research: Research | None = None
    clause_ids_seen: list[str] = field(default_factory=list)
    # The API failed or the money ran out, so this says nothing about answer quality.
    interrupted: bool = False

    @property
    def escalated(self) -> bool:
        return self.research is not None

    @property
    def cost_usd(self) -> float:
        """What improving the first answer cost, not counting the first answer."""
        parts = (self.first_verdict, self.agent_verdict, self.research)
        return sum(p.cost_usd for p in parts if p is not None)


def abstention(reason: str) -> dict[str, Any]:
    return {"status": ABSTAIN, "answer": "", "claims": [], "missing_information": reason}


class AdaptiveAnswerer:
    def __init__(self, verifier: Verifier, researcher: Researcher) -> None:
        self._verifier, self._researcher = verifier, researcher

    @property
    def prompts(self) -> tuple[str, str]:
        """The instructions in use, which are part of what identifies an answer."""
        return self._verifier.system_prompt, self._researcher.instructions

    async def improve(
        self,
        question: str,
        first: dict[str, Any],
        toolbox: ContractToolbox,
        emit: Emit = ignore,
        trace: bool = False,
    ) -> Outcome:
        """Accept the first answer, or replace it with a researched one or an abstention."""
        verdict: Verdict | None = None
        if first["status"] != ABSTAIN:
            try:
                verdict = await self._verify(question, first, toolbox.units, emit)
            except (VerifierError, BudgetExceeded, ProviderError) as err:
                log.warning("verifier unavailable: %s", type(err).__name__)
                return Outcome(first, "unverified", interrupted=_outage(err))
            if verdict.accepted:
                return Outcome(first, "accepted", verdict)
        why = verdict.issue if verdict else "the first attempt found no answer"
        emit(StepEvent("escalate", "Handing over to the research agent", {"why": why}))
        rejected = (first, verdict) if verdict else None
        outcome = await self.research(question, toolbox, rejected, emit, trace)
        outcome.first_verdict = verdict
        return outcome

    async def research(
        self,
        question: str,
        toolbox: ContractToolbox,
        rejected: tuple[dict[str, Any], Verdict] | None = None,
        emit: Emit = ignore,
        trace: bool = False,
    ) -> Outcome:
        result = await self._researcher.run(question, toolbox, rejected, emit, trace)
        seen = list(toolbox.clause_text)

        def outcome(final: dict[str, Any], path: Path, verdict: Verdict | None = None) -> Outcome:
            return Outcome(final, path, None, verdict, result, seen)

        if result.answer is None:
            stopped = outcome(
                abstention(
                    OUTAGES.get(
                        result.stopped,
                        "The research agent stopped before it found a checked answer.",
                    )
                ),
                "agent_stopped",
            )
            stopped.interrupted = result.stopped in OUTAGES
            return stopped
        if result.answer["status"] == ABSTAIN:
            return outcome(result.answer, "agent_abstained")
        try:
            verdict = await self._verify(
                question, result.answer, _cited_first(toolbox, result.answer), emit
            )
        except (VerifierError, BudgetExceeded, ProviderError) as err:
            log.warning("verifier unavailable: %s", type(err).__name__)
            unchecked = outcome(
                abstention("The researched answer could not be verified."), "agent_rejected"
            )
            unchecked.interrupted = _outage(err)
            return unchecked
        if not verdict.accepted:
            return outcome(
                abstention("The researched answer did not pass verification."),
                "agent_rejected",
                verdict,
            )
        return outcome(result.answer, "agent_answered", verdict)

    async def search_portfolio(
        self, question: str, toolbox: ContractToolbox, emit: Emit = ignore, trace: bool = False
    ) -> Outcome:
        """A question across contracts that the register cannot answer.

        Search finds examples, not every example, so the answer never claims to be complete.
        """
        outcome = await self.research(question, toolbox, None, emit, trace)
        if outcome.final["status"] == "answered":
            note = " ".join(filter(None, [outcome.final["missing_information"], NOT_EXHAUSTIVE]))
            outcome.final = {
                **outcome.final,
                "status": "partially_answered",
                "missing_information": note,
            }
        return outcome

    async def _verify(
        self, question: str, answer: dict[str, Any], units: Sequence[EvidenceUnit], emit: Emit
    ) -> Verdict:
        verdict = await asyncio.to_thread(self._verifier.check, question, answer, units)
        emit(StepEvent("verify", "Checking the answer against all the evidence", verdict.as_dict()))
        return verdict


def _outage(err: Exception) -> bool:
    return not isinstance(err, VerifierError)


def _cited_first(toolbox: ContractToolbox, answer: dict[str, Any]) -> list[EvidenceUnit]:
    """Cited units, then the rest, capped so that a long search does not make checking costly."""
    cited = {c["clause_id"] for claim in answer["claims"] for c in claim["citations"]}
    ranked = sorted(toolbox.units, key=lambda u: cited.isdisjoint(u.clause_ids))
    return ranked[:MAX_VERIFIER_UNITS]

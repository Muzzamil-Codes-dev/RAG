"""A spending limit that survives restarts.

Every paid call reserves its worst case before it is sent and settles at its real cost
afterwards. A reservation that would pass the limit raises BudgetExceeded, so the limit
stops spending instead of reporting it. Settled costs are appended to a JSONL file that is
re-read on every reservation, so the server and an evaluation share one limit.

Within one process the limit holds. Reservations live in memory, so two processes that spend
at the same moment can pass it by what is still in flight. A call that was sent but whose
cost is unknown (a timeout, a cancelled request) is charged at its worst case.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from contract_intel.providers.base import LLMProvider, ProviderTimeout, StructuredResult

CHARS_PER_TOKEN = 3  # below the usual 4, so input estimates err on the high side


class BudgetExceeded(RuntimeError):
    """A call was refused because its worst case would pass the limit."""


@dataclass(frozen=True)
class Price:
    """US dollars per million tokens."""

    input: float
    output: float
    cached_input: float | None = None

    def cost(self, input_tokens: int, output_tokens: int, cached_tokens: int = 0) -> float:
        cached_rate = self.input if self.cached_input is None else self.cached_input
        fresh = max(input_tokens - cached_tokens, 0)
        return (
            fresh * self.input + cached_tokens * cached_rate + output_tokens * self.output
        ) / 1_000_000

    def worst_case(self, prompt_chars: int, max_output_tokens: int) -> float:
        return self.cost(prompt_chars // CHARS_PER_TOKEN + 1, max_output_tokens)


class SpendLedger:
    """Total spend against a limit. With no path the ledger lives in memory only."""

    def __init__(self, limit_usd: float, path: Path | None = None) -> None:
        self.limit_usd = limit_usd
        self._path = path
        self._lock = threading.Lock()
        self._memory: list[float] = []
        self._reserved = 0.0

    def _spent(self) -> float:
        if self._path is None:
            return sum(self._memory)
        if not self._path.exists():
            return 0.0
        lines = self._path.read_text(encoding="utf-8").splitlines()
        return sum(float(json.loads(line)["usd"]) for line in lines if line.strip())

    @property
    def spent_usd(self) -> float:
        with self._lock:
            return self._spent()

    def reserve(self, worst_case_usd: float, label: str) -> Reservation:
        with self._lock:
            committed = self._spent() + self._reserved
            if committed + worst_case_usd > self.limit_usd:
                raise BudgetExceeded(
                    f"{label}: up to ${worst_case_usd:.4f} would pass the "
                    f"${self.limit_usd:.2f} limit (${committed:.4f} already committed)"
                )
            self._reserved += worst_case_usd
        return Reservation(self, worst_case_usd, label)

    def _close(self, reserved: float, actual: float | None, label: str) -> None:
        with self._lock:
            self._reserved = max(self._reserved - reserved, 0.0)
            if actual is None:
                return
            if self._path is None:
                self._memory.append(actual)
                return
            entry = {
                "at": datetime.now(UTC).isoformat(timespec="seconds"),
                "label": label,
                "usd": round(actual, 6),
            }
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry) + "\n")


class Reservation:
    """Closed once: settled at the real cost, charged in full when the call was sent but its
    cost is unknown, or released when it cost nothing."""

    def __init__(self, ledger: SpendLedger, amount: float, label: str) -> None:
        self._ledger, self._amount, self._label = ledger, amount, label
        self._open = True

    def settle(self, actual_usd: float) -> None:
        self._finish(actual_usd)

    def charge_in_full(self) -> None:
        self._finish(self._amount)

    def release(self) -> None:
        self._finish(None)

    def _finish(self, actual: float | None) -> None:
        if self._open:
            self._open = False
            self._ledger._close(self._amount, actual, self._label)


class MeteredProvider:
    """An LLMProvider that charges every call to a ledger."""

    def __init__(self, inner: LLMProvider, ledger: SpendLedger, price: Price, label: str) -> None:
        self.model = inner.model
        self._inner, self._ledger, self._price, self._label = inner, ledger, price, label

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult:
        chars = len(system) + len(prompt) + len(json.dumps(schema))
        reservation = self._ledger.reserve(self._price.worst_case(chars, max_tokens), self._label)
        try:
            result = self._inner.generate_structured(system, prompt, schema, max_tokens)
        except ProviderTimeout:
            reservation.charge_in_full()
            raise
        except BaseException:
            reservation.release()
            raise
        reservation.settle(result.usage.cost_usd)
        return result

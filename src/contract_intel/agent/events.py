"""Progress events: what the pipeline is doing, for the live view and the stored trace."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

StepKind = Literal["plan", "retrieve", "generate", "verify", "escalate", "tool", "submit"]


@dataclass(frozen=True)
class StepEvent:
    kind: StepKind
    title: str
    detail: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


Emit = Callable[[StepEvent], None]


def ignore(_: StepEvent) -> None:
    """The default listener."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class InvalidDelegationLimitError(ValueError):
    pass


@dataclass(frozen=True)
class ClaimState:
    required_checks: tuple[str, ...]
    completed_checks: tuple[str, ...]
    delegations: int = 0


@dataclass(frozen=True)
class Specialist:
    id: str
    capabilities: frozenset[str]
    enabled: bool = True


class RouteOutcome(str, Enum):
    DELEGATE = "delegate"
    DONE = "done"
    ESCALATE = "escalate"


@dataclass(frozen=True)
class RouteDecision:
    outcome: RouteOutcome
    specialist_id: str | None = None
    requirement: str | None = None

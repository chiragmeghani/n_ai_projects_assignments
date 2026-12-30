"""Dynamic Claims-Triage Supervisor.

An insurance supervisor routes unfinished checks to available specialists.
Complete only remaining_requirements, select_specialist, and route_next.

Claim, specialist, and decision types plus a Groq-compatible execution shell
are supplied. Pytest is deterministic and makes no provider or network call.

Required behavior:
- remaining_requirements preserves required_checks order and excludes every
  check already present in completed_checks.
- select_specialist ignores disabled specialists and specialists that cover no
  remaining requirement. Rank eligible specialists by most remaining
  requirements covered, then alphabetically by specialist ID. Return None when
  none is eligible. Input list order must not change the selection.
- max_delegations must be a non-negative, non-boolean integer.
- route_next returns DONE when nothing remains.
- Otherwise, return ESCALATE when the delegation count has reached the cap or
  no eligible specialist exists.
- Otherwise, return DELEGATE with the selected specialist ID and the earliest
  remaining requirement that specialist can cover.

Not required: running specialist models, making insurance decisions, cost
calculation, real model calls during evaluation, or a complete claims system.
"""

from __future__ import annotations

from collections.abc import Sequence

from utils.models import (
    ClaimState,
    InvalidDelegationLimitError,
    RouteDecision,
    RouteOutcome,
    Specialist,
)


def remaining_requirements(state: ClaimState) -> tuple[str, ...]:
    completed = set(state.completed_checks)
    return tuple(check for check in state.required_checks if check not in completed)


def select_specialist(
    state: ClaimState,
    specialists: Sequence[Specialist],
) -> Specialist | None:
    remaining = set(remaining_requirements(state))
    eligible = (
        specialist
        for specialist in specialists
        if specialist.enabled and specialist.capabilities & remaining
    )
    # Negated coverage lets min() rank highest coverage first, then smallest ID.
    return min(
        eligible,
        key=lambda specialist: (
            -len(specialist.capabilities & remaining),
            specialist.id,
        ),
        default=None,
    )


def route_next(
    state: ClaimState,
    specialists: Sequence[Specialist],
    max_delegations: int,
) -> RouteDecision:
    if (
        not isinstance(max_delegations, int)
        or isinstance(max_delegations, bool)
        or max_delegations < 0
    ):
        raise InvalidDelegationLimitError(
            f"max_delegations must be a non-negative integer, got {max_delegations!r}"
        )

    remaining = remaining_requirements(state)
    if not remaining:
        return RouteDecision(RouteOutcome.DONE)
    if state.delegations >= max_delegations:
        return RouteDecision(RouteOutcome.ESCALATE)

    specialist = select_specialist(state, specialists)
    if specialist is None:
        return RouteDecision(RouteOutcome.ESCALATE)

    requirement = next(
        check for check in remaining if check in specialist.capabilities
    )
    return RouteDecision(RouteOutcome.DELEGATE, specialist.id, requirement)

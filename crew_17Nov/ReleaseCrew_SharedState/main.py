"""Shared-State Release Crew.

Three supplied specialists inspect a release candidate in declared order.
Complete only make_role_input, make_handoff, and run_crew.

The state, finding, handoff, result types, role field allow-lists, specialist
wrappers, and Groq-compatible specialist are supplied. Pytest uses deterministic
callables, so no provider or network access is required.

Required behavior:
- make_role_input returns a new dictionary containing only allowed state fields,
  with copied values that cannot mutate the original state.
- make_handoff returns only role, finding_id, severity, and summary.
- run_crew follows the supplied specialist sequence, not a hard-coded role order.
- Each specialist receives only fields allowed for its role.
- Normalize every successful finding into SharedFinding using the executing role;
  never copy private_data into shared state or handoffs.
- Accumulate findings and handoffs without overwriting earlier work.
- Return exactly one SpecialistResult per supplied specialist.
- If one specialist raises an exception, record status="failed" and continue.

Not required: choosing a framework, generating personas, parallel execution,
debate rounds, real model calls during evaluation, or deployment.
"""

from __future__ import annotations

from copy import deepcopy

from utils.models import (
    ROLE_FIELD_ALLOWLISTS,
    CrewResult,
    Handoff,
    ReleaseState,
    SharedFinding,
    SpecialistFinding,
    SpecialistResult,
    SpecialistSpec,
)


def make_role_input(state: ReleaseState, allowed_fields: tuple[str, ...]) -> dict:
    # TODO 1: Return a new dictionary containing only allowed_fields that are
    # present in state. Copy mutable values deeply enough that a specialist
    # cannot change the caller-owned ReleaseState through its input.
    role_input = {}
    for field_name in allowed_fields:
        if hasattr(state, field_name):
            value = getattr(state, field_name)
            role_input[field_name] = deepcopy(value)
    return role_input


def make_handoff(role: str, finding: SpecialistFinding) -> Handoff:
    # TODO 2: Construct Handoff with only role, finding_id, severity, and
    # summary. Never include finding.private_data.
    return Handoff(
        role=role,
        finding_id=finding.finding_id,
        severity=finding.severity,
        summary=finding.summary,
    )


def run_crew(
    initial_state: ReleaseState,
    specialists: tuple[SpecialistSpec, ...],
) -> CrewResult:
    # TODO 3: Process the supplied specialist sequence in order. Build each
    # role's allowlisted input, normalize successful findings with the executing
    # role, accumulate shared findings and handoffs, record exactly one result
    # per specialist, and continue after an exception with status="failed".

    # Handle empty specialist sequence
    if not specialists:
        return CrewResult(
            results=(),
            findings=(),
            handoffs=(),
        )

    results: list[SpecialistResult] = []
    findings: list[SharedFinding] = []
    handoffs: list[Handoff] = []

    current_state = initial_state

    for specialist in specialists:
        role = specialist.role
        reviewer = specialist.reviewer

        # Get the allowed fields for this role
        allowed_fields = ROLE_FIELD_ALLOWLISTS.get(role, ())

        # Build role-safe input from current state
        role_input = make_role_input(current_state, allowed_fields)

        try:
            # Call the specialist
            specialist_finding = reviewer(role_input)

            # Normalize the finding into a SharedFinding
            shared_finding = SharedFinding(
                role=role,
                finding_id=specialist_finding.finding_id,
                severity=specialist_finding.severity,
                summary=specialist_finding.summary,
            )

            # Create a bounded handoff (no private_data)
            handoff = make_handoff(role, specialist_finding)

            # Accumulate results
            findings.append(shared_finding)
            handoffs.append(handoff)

            # Record successful result
            result = SpecialistResult(
                role=role,
                status="completed",
                finding_id=specialist_finding.finding_id,
                error=None,
            )
            results.append(result)

            # Update state with new findings and handoffs for next specialist
            current_state = ReleaseState(
                release_id=current_state.release_id,
                change_summary=current_state.change_summary,
                risk_level=current_state.risk_level,
                security_notes=current_state.security_notes,
                build_metrics=current_state.build_metrics,
                ui_report=current_state.ui_report,
                findings=tuple(findings),
                handoffs=tuple(handoffs),
            )

        except Exception:
            # Record failed result and continue
            result = SpecialistResult(
                role=role,
                status="failed",
                finding_id=None,
                error="specialist_failed",
            )
            results.append(result)

    return CrewResult(
        results=tuple(results),
        findings=tuple(findings),
        handoffs=tuple(handoffs),
    )

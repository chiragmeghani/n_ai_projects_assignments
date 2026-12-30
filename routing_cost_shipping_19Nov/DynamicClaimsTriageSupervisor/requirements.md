Problem statement
You are building a supervisor for an insurance-claims workflow. Each claim declares required checks, completed checks, and the number of delegations already used. The supervisor must dynamically select an eligible specialist or stop with a declared terminal decision.




Your Task:

Complete only these three TODO functions in main.py:

remaining_requirements(state)
select_specialist(state, specialists)
route_next(state, specialists, max_delegations)
The claim state, specialist capability records, route decision types, validation error, and Groq-compatible execution shell are supplied.



TODO 1: Find Remaining Requirements

Read state.required_checks in its declared order.
Exclude every check already present in state.completed_checks.
Return the remaining checks as an ordered tuple.


TODO 2: Select the Best Specialist

Ignore disabled specialists.
Ignore specialists whose capabilities cover none of the remaining requirements.
Rank eligible specialists by the number of remaining requirements they can cover, highest first.
If coverage is tied, choose the alphabetically smallest specialist ID.
Return None when no specialist is eligible.
The result must not depend on the input order of the specialist list.


TODO 3: Route the Next Step

Require max_delegations to be a non-negative integer that is not a boolean.
Raise InvalidDelegationLimitError for an invalid limit.
If no requirements remain, return RouteOutcome.DONE.
Otherwise, if state.delegations has reached the limit, return RouteOutcome.ESCALATE.
Otherwise, select the best eligible specialist.
If no specialist is eligible, return RouteOutcome.ESCALATE.
Otherwise, return RouteOutcome.DELEGATE with the selected specialist ID and the earliest remaining requirement that specialist can cover.
Terminal decisions must leave specialist_id and requirement as None.



Example:

remaining requirements: ("identity", "documents", "fraud")
specialist-a capabilities: {"identity"}
specialist-b capabilities: {"identity", "fraud"}

Selected specialist: specialist-b
Assigned requirement: identity
The selected specialist covers the most unfinished checks, while the assigned requirement follows the claim's original requirement order.



Recommended Implementation Order:

Implement remaining_requirements() and preserve declared check order.
Implement select_specialist() with eligibility, coverage ranking, and deterministic tie-breaking.
Implement route_next(), checking DONE first, then escalation conditions, then delegation.

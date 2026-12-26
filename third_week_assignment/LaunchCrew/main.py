"""LaunchCrew — Product-Launch Operations Crew.

Scenario
--------
A launch coordinator (supervisor) routes a product-launch request to only
the specialists it actually needs: a pricing analyst, a market copywriter,
and a compliance reviewer. Compliance depends on pricing and copy (when
those are actually needed for this launch) having already run. The crew
must run independent specialists together where safe, stay within a hard
cap on total specialist consultations, and produce one clear launch-ready
verdict.

Your task
---------
This question has two parts.

1. Write four persona prompts from scratch in prompts/ (only guidance
   comments are provided): pricing_analyst_prompt.txt,
   copywriter_prompt.txt, compliance_prompt.txt, coordinator_prompt.txt.
2. Complete three TODO functions in this file:
   1. build_run_plan
   2. enforce_consultation_budget
   3. aggregate_verdict

Everything else — capability/dependency configuration, phase execution, and
the run_launch_crew orchestrator below — is supplied. Do not modify
utils/state.py, utils/capabilities.py, utils/execution.py, or the
orchestrator/LLM-wiring code in this file.
"""
from __future__ import annotations

import os
from typing import Any, Callable

from dotenv import load_dotenv
from langchain_groq import ChatGroq

from utils.capabilities import DEPENDENCY_GRAPH, SPECIALIST_CAPABILITY
from utils.execution import run_phase
from utils.state import Finding, LaunchRequest

load_dotenv()

DEFAULT_MODEL = "openai/gpt-oss-120b"


def build_run_plan(
    launch_request: LaunchRequest,
    capability_registry: dict[str, str] = SPECIALIST_CAPABILITY,
    dependency_graph: dict[str, list[str]] = DEPENDENCY_GRAPH,
) -> list[list[str]]:
    """Decide which specialists are needed, and batch them into ordered
    phases that respect dependencies.

    TODO 1 contract:
    1. needed_specialists = every specialist ID whose capability (via
       capability_registry) appears in launch_request["needs"].
    2. For each needed specialist, its "active dependencies" are the subset
       of dependency_graph[specialist_id] that are ALSO in
       needed_specialists (a dependency this launch doesn't need is never
       waited on).
    3. Batch needed_specialists into ordered phases: phase 1 contains every
       needed specialist with zero active dependencies; phase 2 contains
       every remaining needed specialist whose active dependencies are all
       satisfied by specialists already placed in phase 1; and so on, until
       every needed specialist is placed in exactly one phase.
    4. Sort specialist IDs alphabetically within each phase, for
       determinism.
    5. Return the resulting list of phases (a list of lists of specialist
       ID strings). If launch_request["needs"] maps to no specialists at
       all, return an empty list. The supplied dependency graph is acyclic
       — you do not need to detect cycles.
    """
    # Step 1: Identify needed specialists based on capabilities
    needed_specialists_set: set[str] = set()
    for specialist_id, capability in capability_registry.items():
        if capability in launch_request["needs"]:
            needed_specialists_set.add(specialist_id)

    if not needed_specialists_set:
        return []

    # Step 2: Build active dependencies (only dependencies that are also needed)
    active_dependencies: dict[str, set[str]] = {}
    for specialist_id in needed_specialists_set:
        all_deps = dependency_graph.get(specialist_id, [])
        active_deps = {dep for dep in all_deps if dep in needed_specialists_set}
        active_dependencies[specialist_id] = active_deps

    # Step 3: Topological sort into phases
    phases: list[list[str]] = []
    placed: set[str] = set()

    while len(placed) < len(needed_specialists_set):
        # Find all specialists whose dependencies are all satisfied
        current_phase: list[str] = []
        for specialist_id in needed_specialists_set:
            if specialist_id not in placed:
                if active_dependencies[specialist_id].issubset(placed):
                    current_phase.append(specialist_id)

        # Sort alphabetically for determinism
        current_phase.sort()
        phases.append(current_phase)

        # Mark all specialists in this phase as placed
        for specialist_id in current_phase:
            placed.add(specialist_id)

    return phases


def enforce_consultation_budget(
    run_plan: list[list[str]],
    max_total_consultations: int,
) -> list[list[str]]:
    """Trim the plan to respect a hard cap on total specialist calls.

    TODO 2 contract:
    1. Walk run_plan's phases in order, keeping a running total of
       specialists included by phases kept so far.
    2. Include an entire phase only if doing so would NOT push the running
       total over max_total_consultations. Never partially include a
       phase — it is included whole or not at all.
    3. Once a phase is excluded for this reason, every phase after it must
       also be excluded (a later phase may depend on a specialist in the
       excluded phase, so it can no longer safely run either).
    4. Return the resulting (possibly shorter) list of phases. If the very
       first phase already exceeds max_total_consultations by itself,
       return an empty list.
    """
    executed_phases: list[list[str]] = []
    running_total = 0

    for phase in run_plan:
        phase_size = len(phase)
        if running_total + phase_size <= max_total_consultations:
            executed_phases.append(phase)
            running_total += phase_size
        else:
            # Once we exclude a phase for budget, all subsequent phases are excluded
            break

    return executed_phases


def aggregate_verdict(
    findings_by_specialist: dict[str, Finding],
    needed_specialists: list[str],
    executed_plan: list[list[str]],
) -> dict[str, Any]:
    """Combine specialist findings into one launch-readiness verdict.

    TODO 3 contract:
    1. executed_specialists = the flattened set of every specialist ID
       across every phase in executed_plan.
    2. skipped_for_budget = every specialist in needed_specialists that is
       NOT in executed_specialists, sorted alphabetically.
    3. blocked_by = every specialist ID in executed_specialists whose
       finding in findings_by_specialist has "status" != "ok" — including
       a specialist with no entry in findings_by_specialist at all — sorted
       alphabetically.
    4. launch_ready = True only if both skipped_for_budget and blocked_by
       are empty; False otherwise.
    5. Return exactly:
       {"launch_ready": bool, "blocked_by": list[str], "skipped_for_budget": list[str]}
    """
    # Step 1: Get executed specialists from all phases
    executed_specialists: set[str] = set()
    for phase in executed_plan:
        executed_specialists.update(phase)

    # Step 2: Find skipped specialists
    skipped_for_budget = sorted([s for s in needed_specialists if s not in executed_specialists])

    # Step 3: Find blocked specialists
    blocked_by: list[str] = []
    for specialist_id in executed_specialists:
        finding = findings_by_specialist.get(specialist_id)
        if finding is None or finding.get("status") != "ok":
            blocked_by.append(specialist_id)
    blocked_by.sort()

    # Step 4: Determine launch readiness
    launch_ready = len(skipped_for_budget) == 0 and len(blocked_by) == 0

    return {
        "launch_ready": launch_ready,
        "blocked_by": blocked_by,
        "skipped_for_budget": skipped_for_budget,
    }


# ---------------------------------------------------------------------------
# Supplied: orchestration. Do not modify below this line.
# ---------------------------------------------------------------------------


def run_launch_crew(
    launch_request: LaunchRequest,
    specialist_fns: dict[str, Callable[[dict[str, Any]], Finding]],
    max_total_consultations: int = 10,
) -> dict[str, Any]:
    """Supplied orchestrator. Calls your three functions in order. This is
    what both the tests and the app call — do not modify it."""
    plan = build_run_plan(launch_request)
    executed_plan = enforce_consultation_budget(plan, max_total_consultations)

    findings: dict[str, Finding] = {}
    for phase in executed_plan:
        # Later phases (e.g. compliance, which depends on pricing/copy) must
        # see every finding produced by earlier phases, not just the
        # original request payload.
        phase_payload = {**launch_request["payload"], "prior_findings": dict(findings)}
        findings.update(run_phase(phase, specialist_fns, phase_payload))

    needed_specialists = [
        specialist_id
        for specialist_id, capability in SPECIALIST_CAPABILITY.items()
        if capability in launch_request["needs"]
    ]
    verdict = aggregate_verdict(findings, needed_specialists, executed_plan)

    return {
        "plan": plan,
        "executed_plan": executed_plan,
        "findings": findings,
        "verdict": verdict,
    }


def _load_prompt(name: str) -> str:
    path = os.path.join(os.path.dirname(__file__), "prompts", name)
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read().strip()


def build_llm() -> ChatGroq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY is required to call Groq.")
    return ChatGroq(model=os.getenv("GROQ_MODEL", DEFAULT_MODEL), api_key=api_key)


def make_specialist_fn(llm: Any, prompt_name: str) -> Callable[[dict[str, Any]], Finding]:
    prompt = _load_prompt(prompt_name)

    def specialist_fn(payload: dict[str, Any]) -> Finding:
        response = llm.invoke([{"role": "system", "content": prompt}, {"role": "user", "content": str(payload)}])
        text = str(getattr(response, "content", "") or "")
        status = "blocked" if text.strip().upper().startswith("BLOCKED") else "ok"
        return {"status": status, "summary": text}

    return specialist_fn


def main() -> None:
    llm = build_llm()
    specialist_fns = {
        "pricing_analyst": make_specialist_fn(llm, "pricing_analyst_prompt.txt"),
        "market_copywriter": make_specialist_fn(llm, "copywriter_prompt.txt"),
        "compliance_reviewer": make_specialist_fn(llm, "compliance_prompt.txt"),
    }
    launch_request: LaunchRequest = {
        "launch_id": "demo-launch",
        "needs": ["pricing", "copy", "compliance"],
        "payload": {"product_name": "Nimbus Kettle", "target_price_usd": 39, "market": "US"},
    }
    result = run_launch_crew(launch_request, specialist_fns)
    print(result["verdict"])


if __name__ == "__main__":
    main()

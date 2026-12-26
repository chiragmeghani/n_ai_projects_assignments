# LaunchCrew - Three TODOs Summary

## Overview
Build a supervisor-coordinated crew where:
- **Pricing Analyst** and **Market Copywriter** work independently (Phase 1)
- **Compliance Reviewer** checks their combined output (Phase 2, depends on Phase 1 results)
- System stays within a hard cap on total specialist consultations
- Every run ends in one aggregated launch-readiness verdict

---

## TODO 1: `build_run_plan(launch_request, capability_registry, dependency_graph)`

### Contract:
1. **needed_specialists**: Find every specialist ID whose capability (via `capability_registry`) appears in `launch_request["needs"]`
   - Example: if needs=["pricing", "copy"], then needed = ["pricing_analyst", "market_copywriter"]

2. **Active Dependencies**: For each needed specialist, filter their dependencies from `dependency_graph` to only include those ALSO in needed_specialists
   - Dependency on a specialist this launch doesn't need is not waited on
   - Example: If compliance_reviewer depends on [pricing_analyst, market_copywriter] but only copy is needed, then compliance only depends on market_copywriter

3. **Phase Batching** (topological sort):
   - Phase 1: All needed specialists with zero active dependencies
   - Phase 2: All remaining needed specialists whose active dependencies are all in Phase 1
   - Phase N: Continue until all needed specialists placed
   - Each specialist appears exactly once

4. **Determinism**: Sort specialist IDs alphabetically within each phase

5. **Return**: List of phases (list of lists of specialist ID strings)
   - Empty list if launch_request["needs"] maps to no specialists

### Example:
```python
Input: needs=["pricing", "copy", "compliance"]
Output: [
	["market_copywriter", "pricing_analyst"],  # Phase 1 - no dependencies
	["compliance_reviewer"]                     # Phase 2 - depends on Phase 1
]
```

---

## TODO 2: `enforce_consultation_budget(run_plan, max_total_consultations)`

### Contract:
1. **Walk phases in order**, tracking running total of specialists included

2. **Include entire phases only** if they don't exceed `max_total_consultations`
   - Never partially include a phase
   - If a phase would push total over budget, exclude it entirely

3. **Stop on first exclusion**: Once a phase is excluded for budget reasons, every subsequent phase must also be excluded
   - Later phases may depend on excluded specialists, so they can't safely run

4. **Return**: Possibly shorter list of phases
   - If first phase alone exceeds budget, return empty list

### Example:
```python
Input: plan=[["pricing_analyst", "market_copywriter"], ["compliance_reviewer"]], 
	   max_total_consultations=2
Output: [["market_copywriter", "pricing_analyst"]]  # Phase 2 would make total=3
```

---

## TODO 3: `aggregate_verdict(findings_by_specialist, needed_specialists, executed_plan)`

### Contract:
1. **executed_specialists**: Flatten all specialist IDs from all phases in executed_plan

2. **skipped_for_budget**: Specialists in needed_specialists BUT NOT in executed_specialists
   - Sorted alphabetically
   - These specialists were needed but never got to run due to budget cap

3. **blocked_by**: Specialists in executed_specialists whose finding has status != "ok"
   - Includes specialists with no entry in findings_by_specialist
   - Sorted alphabetically
   - These specialists found actual problems

4. **launch_ready**: True only if BOTH skipped_for_budget AND blocked_by are empty

5. **Return**:
```python
{
	"launch_ready": bool,
	"blocked_by": list[str],      # Specialists that found problems
	"skipped_for_budget": list[str] # Specialists that never ran due to budget
}
```

### Key Distinction:
- **blocked_by**: "We checked this specialist and they found a problem"
- **skipped_for_budget**: "We never got to check this specialist because we ran out of budget"

---

## Specialist Capability Mapping
```python
SPECIALIST_CAPABILITY = {
	"pricing_analyst": "pricing",
	"market_copywriter": "copy",
	"compliance_reviewer": "compliance",
}

DEPENDENCY_GRAPH = {
	"pricing_analyst": [],                           # No dependencies
	"market_copywriter": [],                         # No dependencies
	"compliance_reviewer": ["pricing_analyst", "market_copywriter"],  # Depends on both
}
```

---

## Orchestration Flow (from `run_launch_crew`)
1. Call `build_run_plan` → get planned phases
2. Call `enforce_consultation_budget` → get executable phases (respecting budget)
3. For each phase in executed phases:
   - Run all specialists in parallel
   - Later phases see findings from earlier phases via "prior_findings" key
4. Call `aggregate_verdict` → produce final launch-readiness verdict

---

## Test Cases to Consider

### Case 1: Copy-only launch
- needs=["copy"]
- needed_specialists=["market_copywriter"]
- plan=[["market_copywriter"]]
- Never invokes pricing or compliance

### Case 2: Full launch
- needs=["pricing", "copy", "compliance"]
- needed_specialists=["pricing_analyst", "market_copywriter", "compliance_reviewer"]
- plan=[["market_copywriter", "pricing_analyst"], ["compliance_reviewer"]]

### Case 3: Budget exceeded (Phase 1 fits, Phase 2 doesn't)
- needs=["pricing", "copy", "compliance"]
- max_total_consultations=2
- executed_plan=[["market_copywriter", "pricing_analyst"]]
- verdict: {"launch_ready": False, "blocked_by": [], "skipped_for_budget": ["compliance_reviewer"]}

### Case 4: Budget exceeded (Phase 1 too large)
- needs=["pricing", "copy", "compliance"]
- max_total_consultations=1
- executed_plan=[]
- verdict: {"launch_ready": False, "blocked_by": [], "skipped_for_budget": ["pricing_analyst", "market_copywriter", "compliance_reviewer"]}

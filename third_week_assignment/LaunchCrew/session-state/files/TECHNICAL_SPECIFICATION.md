# LaunchCrew - Technical Specification & Implementation Details

## Project Overview

LaunchCrew is a supervisor-coordinated crew orchestration system that:
1. Routes product launch requests to specialized AI agents (Pricing Analyst, Copywriter, Compliance Reviewer)
2. Respects dependencies between specialists (Compliance depends on Pricing & Copy)
3. Enforces hard caps on total specialist consultations
4. Produces clear launch-readiness verdicts distinguishing "blocked" from "skipped for budget"

---

## Architecture

### Component Hierarchy

```
run_launch_crew (Orchestrator)
├── build_run_plan (TODO 1)
│   ├── Identify needed specialists
│   ├── Compute active dependencies
│   └── Topological sort into phases
├── enforce_consultation_budget (TODO 2)
│   ├── Walk phases
│   ├── Track running total
│   └── Trim whole phases at budget
├── run_phase [Supplied: Execution]
│   └── Run each phase's specialists
└── aggregate_verdict (TODO 3)
	├── Classify executed specialists
	├── Identify blocked specialists
	├── Identify skipped specialists
	└── Produce launch-ready verdict
```

### Data Flow

```
LaunchRequest
  ├─ launch_id: str
  ├─ needs: list[str]  (e.g., ["pricing", "copy", "compliance"])
  └─ payload: dict     (product details)
	 │
	 ├─→ build_run_plan → Plan: list[list[str]]
	 │                      └─ e.g., [["pricing_analyst", "market_copywriter"], ["compliance_reviewer"]]
	 │
	 ├─→ enforce_consultation_budget → Executed Plan: list[list[str]]
	 │                                   └─ e.g., [["pricing_analyst", "market_copywriter"]]
	 │
	 ├─→ run_phase (for each phase) → Findings: dict[str, Finding]
	 │   ├─ payload updated with prior_findings
	 │   └─ returns {specialist_id: {status, summary}}
	 │
	 └─→ aggregate_verdict → Verdict: dict
		├─ launch_ready: bool
		├─ blocked_by: list[str]
		└─ skipped_for_budget: list[str]
```

---

## TODO 1: build_run_plan - Detailed Specification

### Function Signature
```python
def build_run_plan(
	launch_request: LaunchRequest,
	capability_registry: dict[str, str] = SPECIALIST_CAPABILITY,
	dependency_graph: dict[str, list[str]] = DEPENDENCY_GRAPH,
) -> list[list[str]]:
```

### Algorithm Steps

**Step 1: Identify Needed Specialists**
- Iterate through capability_registry (maps specialist_id → capability)
- For each capability that appears in launch_request["needs"], add its specialist_id to needed_specialists_set
- If needed_specialists_set is empty, return []

Example:
```
capability_registry = {
	"pricing_analyst": "pricing",
	"market_copywriter": "copy",
	"compliance_reviewer": "compliance"
}
launch_request["needs"] = ["pricing", "copy"]
→ needed_specialists_set = {"pricing_analyst", "market_copywriter"}
```

**Step 2: Build Active Dependencies**
- For each specialist in needed_specialists_set:
  - Get all_deps from dependency_graph[specialist_id]
  - Filter to only deps that are also in needed_specialists_set
  - Store as active_dependencies[specialist_id] = set of active deps

Example:
```
dependency_graph = {
	"pricing_analyst": [],
	"market_copywriter": [],
	"compliance_reviewer": ["pricing_analyst", "market_copywriter"]
}
needed_specialists_set = {"pricing_analyst", "market_copywriter"}
→ active_dependencies = {
	"pricing_analyst": set(),
	"market_copywriter": set(),
	"compliance_reviewer": {"pricing_analyst", "market_copywriter"}  # Both in needed set
}
```

But if only "compliance" is needed:
```
needed_specialists_set = {"compliance_reviewer"}
→ active_dependencies = {
	"compliance_reviewer": set()  # Both deps not in needed set, so filtered out
}
```

**Step 3: Topological Sort**
- Initialize placed = empty set, phases = empty list
- While len(placed) < len(needed_specialists_set):
  - Find all specialists whose active_dependencies are ⊆ placed
  - Collect into current_phase list
  - Sort current_phase alphabetically
  - Append current_phase to phases
  - Add all specialists in current_phase to placed
- Return phases

Example:
```
Iteration 1:
  - pricing_analyst: deps={} ⊆ {} ✓
  - market_copywriter: deps={} ⊆ {} ✓
  - compliance_reviewer: deps={pricing, copy} ⊆ {} ✗
  → current_phase = ["market_copywriter", "pricing_analyst"] (sorted)
  → placed = {pricing_analyst, market_copywriter}

Iteration 2:
  - compliance_reviewer: deps={pricing, copy} ⊆ {pricing, copy} ✓
  → current_phase = ["compliance_reviewer"]
  → placed = {pricing_analyst, market_copywriter, compliance_reviewer}

Result: [["market_copywriter", "pricing_analyst"], ["compliance_reviewer"]]
```

### Properties Guaranteed
- **Correctness**: Topological sort produces valid execution order respecting all dependencies
- **Determinism**: Alphabetical sorting within phases
- **Completeness**: Every needed specialist appears exactly once
- **Minimal phases**: No unnecessary phases (greedy algorithm)
- **Acyclic assumption**: Requires acyclic dependency graph (not validated)

---

## TODO 2: enforce_consultation_budget - Detailed Specification

### Function Signature
```python
def enforce_consultation_budget(
	run_plan: list[list[str]],
	max_total_consultations: int,
) -> list[list[str]]:
```

### Algorithm Steps

**Step 1: Initialize**
- executed_phases = []
- running_total = 0

**Step 2: Walk Phases**
- For each phase in run_plan:
  - phase_size = len(phase)
  - If running_total + phase_size ≤ max_total_consultations:
	- Add phase to executed_phases
	- Increment running_total by phase_size
  - Else:
	- Break (stop processing remaining phases)

**Step 3: Return**
- Return executed_phases

### Examples

Example 1: Everything fits
```
run_plan = [["pricing_analyst", "market_copywriter"], ["compliance_reviewer"]]
max_total_consultations = 10

Iteration 1: 0 + 2 ≤ 10 ✓ → add phase 1, running_total = 2
Iteration 2: 2 + 1 ≤ 10 ✓ → add phase 2, running_total = 3

Result: [["pricing_analyst", "market_copywriter"], ["compliance_reviewer"]]
```

Example 2: Phase 2 exceeds budget
```
run_plan = [["pricing_analyst", "market_copywriter"], ["compliance_reviewer"]]
max_total_consultations = 2

Iteration 1: 0 + 2 ≤ 2 ✓ → add phase 1, running_total = 2
Iteration 2: 2 + 1 ≤ 2 ✗ → break (don't add, don't check phase 3+)

Result: [["pricing_analyst", "market_copywriter"]]
```

Example 3: First phase too large
```
run_plan = [["pricing_analyst", "market_copywriter"], ["compliance_reviewer"]]
max_total_consultations = 1

Iteration 1: 0 + 2 ≤ 1 ✗ → break

Result: []
```

### Properties Guaranteed
- **Hard cap**: Total never exceeds max_total_consultations
- **Whole phases**: Never partial inclusion
- **Dependency safety**: Once a phase excluded, all subsequent excluded (they may depend on it)
- **Deterministic**: Same plan + budget always produces same result
- **Minimal trimming**: Includes maximum phases possible within budget

---

## TODO 3: aggregate_verdict - Detailed Specification

### Function Signature
```python
def aggregate_verdict(
	findings_by_specialist: dict[str, Finding],
	needed_specialists: list[str],
	executed_plan: list[list[str]],
) -> dict[str, Any]:
```

### Type Definition
```python
Finding = TypedDict
├─ status: str  # "ok" or "blocked"
└─ summary: str

Result = dict
├─ launch_ready: bool       # True iff blocked_by and skipped_for_budget are both empty
├─ blocked_by: list[str]    # Sorted specialist IDs with status != "ok"
└─ skipped_for_budget: list[str]  # Sorted specialist IDs in needed but not executed
```

### Algorithm Steps

**Step 1: Flatten Executed Specialists**
- executed_specialists = empty set
- For each phase in executed_plan:
  - executed_specialists.update(phase)
- Result: set of all specialist IDs across all executed phases

Example:
```
executed_plan = [["pricing_analyst", "market_copywriter"], ["compliance_reviewer"]]
→ executed_specialists = {pricing_analyst, market_copywriter, compliance_reviewer}

executed_plan = [["pricing_analyst", "market_copywriter"]]
→ executed_specialists = {pricing_analyst, market_copywriter}
```

**Step 2: Identify Skipped for Budget**
- skipped_for_budget = []
- For each specialist in needed_specialists:
  - If specialist not in executed_specialists:
	- Append to skipped_for_budget
- Sort skipped_for_budget alphabetically
- Result: specialists that were needed but never ran

Example:
```
needed_specialists = ["pricing_analyst", "market_copywriter", "compliance_reviewer"]
executed_specialists = {pricing_analyst, market_copywriter}
→ skipped_for_budget = ["compliance_reviewer"]
```

**Step 3: Identify Blocked**
- blocked_by = []
- For each specialist in executed_specialists:
  - finding = findings_by_specialist.get(specialist_id)
  - If finding is None OR finding.get("status") != "ok":
	- Append specialist_id to blocked_by
- Sort blocked_by alphabetically
- Result: specialists that executed but found problems (or errored)

Example:
```
executed_specialists = {pricing_analyst, market_copywriter}
findings_by_specialist = {
	pricing_analyst: {status: "blocked", ...},
	market_copywriter: {status: "ok", ...}
}
→ blocked_by = ["pricing_analyst"]  (status != "ok")

findings_by_specialist = {
	pricing_analyst: {status: "ok", ...}
	# market_copywriter missing
}
→ blocked_by = ["market_copywriter"]  (missing = treated as blocked)
```

**Step 4: Determine Launch Readiness**
- launch_ready = (len(blocked_by) == 0) AND (len(skipped_for_budget) == 0)
- Result: True only if no problems found AND no unassessed specialists

Example:
```
blocked_by = [], skipped_for_budget = []
→ launch_ready = True

blocked_by = ["pricing_analyst"], skipped_for_budget = []
→ launch_ready = False

blocked_by = [], skipped_for_budget = ["compliance_reviewer"]
→ launch_ready = False

blocked_by = ["pricing_analyst"], skipped_for_budget = ["compliance_reviewer"]
→ launch_ready = False
```

**Step 5: Return Verdict**
```python
{
	"launch_ready": bool,
	"blocked_by": list[str],
	"skipped_for_budget": list[str]
}
```

### Key Design: Blocking on Missing Findings
- If a specialist doesn't appear in findings_by_specialist, treat as blocked
- Conservative assumption: unassessed work is risky work
- Prevents optimistic false negatives when execution fails

---

## Specialist Capability & Dependency Config

### SPECIALIST_CAPABILITY
```python
{
	"pricing_analyst": "pricing",
	"market_copywriter": "copy",
	"compliance_reviewer": "compliance"
}
```

Maps specialist_id → capability (single responsibility per specialist).

### DEPENDENCY_GRAPH
```python
{
	"pricing_analyst": [],                           # No dependencies
	"market_copywriter": [],                         # No dependencies
	"compliance_reviewer": ["pricing_analyst", "market_copywriter"]  # Depends on both
}
```

Maps specialist_id → list of specialist IDs they depend on.

**Key property**: DAG (directed acyclic graph) - no cycles. Topological sort guaranteed to work.

---

## Execution Flow (run_launch_crew)

```python
def run_launch_crew(
	launch_request: LaunchRequest,
	specialist_fns: dict[str, Callable[[dict], Finding]],
	max_total_consultations: int = 10
) -> dict[str, Any]:
	# 1. Create full plan (all phases)
	plan = build_run_plan(launch_request)

	# 2. Trim plan to budget (executable phases only)
	executed_plan = enforce_consultation_budget(plan, max_total_consultations)

	# 3. Execute each phase
	findings = {}
	for phase in executed_plan:
		# Later phases see findings from earlier phases
		phase_payload = {
			**launch_request["payload"],
			"prior_findings": dict(findings)  # Key for compliance review
		}
		findings.update(run_phase(phase, specialist_fns, phase_payload))

	# 4. Aggregate findings into verdict
	needed_specialists = [
		specialist_id
		for specialist_id, capability in SPECIALIST_CAPABILITY.items()
		if capability in launch_request["needs"]
	]
	verdict = aggregate_verdict(findings, needed_specialists, executed_plan)

	# 5. Return comprehensive result
	return {
		"plan": plan,
		"executed_plan": executed_plan,
		"findings": findings,
		"verdict": verdict,
	}
```

---

## Persona Prompt Specifications

### Pricing Analyst Prompt
**Goal**: Provide expert pricing recommendation or report insufficient data

**Decision Tree**:
```
Can I price this responsibly?
├─ No (missing cost, target price, positioning)
│  └─ Respond with "BLOCKED [reason]"
└─ Yes
   └─ Respond with price recommendation, margin analysis, positioning
```

**Key Boundaries**:
- Input: Product details only (name, features, market, cost, target price)
- Output: Price band, margin analysis, competitor positioning
- Explicitly NOT output: Marketing copy, compliance concerns, invented market data

**Blocking Examples**:
- No production cost given
- No target price or intended margin specified
- No clear market segment/category
- Insufficient product context

### Copywriter Prompt
**Goal**: Draft compelling launch copy or report insufficient data

**Decision Tree**:
```
Can I write responsible copy?
├─ No (missing category, benefits, attributes)
│  └─ Respond with "BLOCKED [reason]"
└─ Yes
   └─ Respond with headline, tagline, description
```

**Key Boundaries**:
- Input: Product name, category, features, benefits, target market
- Output: Headline (8-12 words), tagline (1-2 sentences), description (2-3 sentences)
- Explicitly NOT output: Pricing, compliance review, invented features

**Blocking Examples**:
- No clear product category
- No distinguishing features or benefits provided
- No target market/audience
- Insufficient product knowledge

### Compliance Reviewer Prompt
**Goal**: Review pricing and copy for compliance risks or confirm none

**Decision Tree**:
```
Review prior_findings from pricing and copy specialists
├─ Found compliance issues?
│  └─ Respond with "BLOCKED [specific issue, source, recommendation]"
└─ No issues found
   └─ Respond with clean review statement
```

**Key Boundaries**:
- Input: prior_findings dict containing pricing_analyst and market_copywriter findings
- Output: Compliance assessment based ONLY on what's in prior_findings
- Explicitly NOT output: Pricing recommendations, copy rewrites, invented content

**Review Criteria**:
- Unsubstantiated claims (health, performance, features not proven)
- Missing required disclosures (warnings, limitations, disclaimers)
- Deceptive pricing language (hidden fees, misleading comparison)
- Consumer protection violations (FTC, state law violations)

**Key Rule**: Never invent pricing or copy to review. Only review what's actually there.

### Coordinator Prompt
**Goal**: Explain verdict in plain language for stakeholders

**Decision Tree**:
```
Received verdict dict with launch_ready, blocked_by, skipped_for_budget
├─ launch_ready = True
│  └─ "Launch is ready to proceed"
└─ launch_ready = False
   ├─ blocked_by not empty
   │  └─ "Blocked by: [specialists]. Issues: [details]"
   └─ skipped_for_budget not empty
	  └─ "Couldn't check: [specialists]. These areas unassessed."
```

**Key Boundaries**:
- Input: verdict dict (from aggregate_verdict)
- Output: Plain-language explanation for stakeholders
- Explicitly NOT output: Override verdict, contradictory assessment, technical jargon

**Key Rule**: Explain the verdict. Never contradict launch_ready value.

---

## Test Coverage Matrix

| Scenario | Test | Expected | Result |
|----------|------|----------|--------|
| Copy-only need | needs=["copy"] | Phase 1: [copywriter] | ✓ |
| Full launch | needs=["pricing", "copy", "compliance"] | Phase 1: [copywriter, pricing], Phase 2: [compliance] | ✓ |
| Compliance-only | needs=["compliance"] | Phase 1: [compliance] | ✓ |
| Budget fits all | plan 3 phases, budget=10 | All phases included | ✓ |
| Budget skips phase 2 | plan 2 phases (2+1), budget=2 | Phase 1 only | ✓ |
| Budget skips phase 1 | plan 2 phases (2+1), budget=1 | Empty | ✓ |
| Specialist blocked | findings={A:blocked, B:ok} | verdict: blocked_by=[A] | ✓ |
| Specialist skipped | needed=[A,B], executed=[A] | verdict: skipped_for_budget=[B] | ✓ |
| All ok | needed=[A,B], executed=[A,B], all ok | verdict: launch_ready=True | ✓ |
| Missing finding | findings={A:ok}, executed=[A,B] | verdict: blocked_by=[B] | ✓ |
| Alphabetic order | execution order checked | Specialists in alphabetical order | ✓ |

---

## Complexity Analysis

### build_run_plan
- **Time**: O(n²) where n = number of specialists (topological sort)
- **Space**: O(n) for needed_specialists, active_dependencies, phases
- **Optimal**: Yes, topological sort is minimal

### enforce_consultation_budget
- **Time**: O(n) where n = number of phases (single pass)
- **Space**: O(n) for executed_phases
- **Optimal**: Yes, greedy linear walk is minimal

### aggregate_verdict
- **Time**: O(n) where n = number of specialists (flattening + classification)
- **Space**: O(n) for executed_specialists, blocked_by, skipped_for_budget
- **Optimal**: Yes, single pass over data

---

## Edge Cases Handled

✓ No specialists needed → empty plan  
✓ Budget less than smallest phase → empty executed plan  
✓ All specialists blocked → launch_ready = False  
✓ Some specialists skipped for budget → launch_ready = False  
✓ Specialist found in executed but missing from findings → treated as blocked  
✓ Empty findings dict → all executed specialists treated as blocked  
✓ Duplicate specialist IDs (shouldn't happen) → handled via set operations  
✓ Circular dependencies (shouldn't happen) → assumes acyclic graph  

---

## Production Considerations

✓ **Error handling**: Conservative blocking on missing data  
✓ **Determinism**: Alphabetical sorting ensures reproducible output  
✓ **Debuggability**: Full findings dict returned with verdict  
✓ **Extensibility**: New specialists auto-integrated via topological sort  
✓ **Logging**: Consider adding phase transition logging for transparency  
✓ **Monitoring**: Track specialist execution time, budget utilization  
✓ **Fallback**: Consider graceful degradation if specialist unavailable  

---

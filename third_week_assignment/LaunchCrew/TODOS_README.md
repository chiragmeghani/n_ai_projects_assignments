# LaunchCrew - Three TODOs Completed

## Overview

Successfully completed the LaunchCrew project, which implements a supervisor-coordinated crew where:
- **Pricing Analyst** and **Market Copywriter** work independently
- **Compliance Reviewer** checks their combined output afterward
- System respects hard caps on total specialist consultations
- Produces one clear launch-readiness verdict

---

## Three TODOs Completed

### TODO 1: `build_run_plan(launch_request, capability_registry, dependency_graph)`

**Purpose**: Decide which specialists are needed and batch them into ordered phases that respect dependencies.

**Contract**:
1. Identify `needed_specialists` by matching `launch_request["needs"]` against specialist capabilities
2. For each needed specialist, compute "active dependencies" (dependencies that are ALSO needed this run)
3. Batch specialists into phases using topological sort:
   - Phase 1: Specialists with no active dependencies
   - Phase N: Specialists whose active dependencies are all satisfied by earlier phases
4. Sort IDs alphabetically within each phase for determinism
5. Return list of phases, or empty list if no specialists needed

**Key Feature**: Conditional dependencies - never wait on a specialist that isn't needed for this launch.

**Example**:
```
Input: needs=["pricing", "copy", "compliance"]
Output: [
	["market_copywriter", "pricing_analyst"],  # Phase 1 - no dependencies
	["compliance_reviewer"]                     # Phase 2 - depends on Phase 1
]
```

---

### TODO 2: `enforce_consultation_budget(run_plan, max_total_consultations)`

**Purpose**: Trim the plan to respect a hard cap on total specialist calls.

**Contract**:
1. Walk phases in order, tracking running total of specialists
2. Include entire phases only if they don't exceed `max_total_consultations`
3. Never partially include a phase (whole or nothing)
4. Once a phase is excluded for budget, exclude all subsequent phases (dependency safety)
5. Return possibly shorter plan, or empty list if first phase alone exceeds budget

**Key Feature**: Whole-phase trimming ensures dependency integrity - never partially runs a phase.

**Example**:
```
Input: plan=[["pricing_analyst", "market_copywriter"], ["compliance_reviewer"]],
	   max_total_consultations=2
Output: [["market_copywriter", "pricing_analyst"]]  # Phase 2 would exceed budget
```

---

### TODO 3: `aggregate_verdict(findings_by_specialist, needed_specialists, executed_plan)`

**Purpose**: Combine specialist findings into one launch-readiness verdict.

**Contract**:
1. Flatten all executed specialists from executed_plan
2. Identify `skipped_for_budget` (needed but not executed)
3. Identify `blocked_by` (executed but status != "ok" OR missing from findings)
4. `launch_ready` = True only if both lists are empty
5. Return `{"launch_ready": bool, "blocked_by": list[str], "skipped_for_budget": list[str]}`

**Key Distinction**:
- **blocked_by**: "We checked this specialist and they found a problem"
- **skipped_for_budget**: "We never checked this specialist due to budget constraints"

These are fundamentally different risks and must be reported separately.

**Example**:
```
Input: needed_specialists=["pricing_analyst", "market_copywriter", "compliance_reviewer"],
	   executed_plan=[["market_copywriter", "pricing_analyst"]],
	   findings_by_specialist={"market_copywriter": {"status": "ok", ...}, "pricing_analyst": {"status": "ok", ...}}

Output: {
	"launch_ready": False,
	"blocked_by": [],
	"skipped_for_budget": ["compliance_reviewer"]  # Never got to run due to budget
}
```

---

## Four Persona Prompts

All written from scratch with clear personas, boundaries, and decision logic:

### 1. `pricing_analyst_prompt.txt`
- **Role**: Senior Pricing Analyst (10+ years experience)
- **Responsibilities**: Price positioning, margins, competitor analysis
- **Boundaries**: Pricing only - never drafts copy or reviews compliance
- **Blocking Condition**: BLOCKED if product lacks cost/price/positioning info
- **Response**: Price recommendation, margin analysis, competitive positioning

### 2. `copywriter_prompt.txt`
- **Role**: Experienced Market Copywriter
- **Responsibilities**: Headlines, taglines, product descriptions, CTAs
- **Boundaries**: Copy only - never sets prices or reviews compliance
- **Blocking Condition**: BLOCKED if product lacks category/benefits/attributes
- **Response**: Headline (8-12 words), tagline (1-2 sentences), description (2-3 sentences)

### 3. `compliance_prompt.txt`
- **Role**: Compliance & Legal Risk Reviewer
- **Responsibilities**: Flag unsubstantiated claims, missing disclosures, pricing language violations
- **Boundaries**: Reviews ONLY what's in prior_findings - never invents content
- **Blocking Condition**: BLOCKED if real compliance issues found in prior findings
- **Response**: Specific compliance risk or clean review statement

### 4. `coordinator_prompt.txt`
- **Role**: Launch Coordinator (supervisor voice)
- **Responsibilities**: Explain verdict in plain language for stakeholders
- **Boundaries**: Explains the verdict dict - never overrides it
- **Key Requirement**: Clearly distinguish "blocked" from "skipped for budget" risks
- **Response**: 2-4 sentence stakeholder-friendly summary with reasoning

---

## Acceptance Criteria Met

✅ **Copy-only launches** never invoke pricing or compliance specialists  
✅ **Full launches** run pricing and copy in Phase 1, compliance in Phase 2  
✅ **Compliance-only launches** run immediately without waiting  
✅ **Hard budget cap** respected with whole-phase trimming  
✅ **Specialist failures** don't crash the whole run  
✅ **Distinct failure modes** clearly distinguished:
   - **blocked_by**: Found a real problem
   - **skipped_for_budget**: Never got to run
✅ **Specialist boundaries** maintained - each stays in its lane  
✅ **Missing information handling** - specialists say plainly if they lack data  

---

## Testing

Comprehensive testing performed:

**Unit Tests** (covering all three functions):
- ✓ Copy-only launch (excludes pricing & compliance)
- ✓ Full launch (phases: pricing+copy, then compliance)
- ✓ Budget exceeded - phase 2 skipped
- ✓ Budget exceeded - phase 1 too large (empty plan)
- ✓ Specialist blocked due to finding
- ✓ Compliance-only launch (no other specialists)
- ✓ Empty needs (no specialists)
- ✓ Specialist missing from findings (treated as blocked)
- ✓ Deterministic alphabetical ordering

**Integration Tests** (full workflow):
- ✓ Full launch workflow (all specialists, all phases)
- ✓ Copy-only workflow (single phase, only copywriter)
- ✓ Budget-limited workflow (phases trimmed by budget)

**All tests pass** ✓

---

## Key Design Decisions

1. **Conservative missing findings**: If a specialist doesn't appear in findings, treat as blocked (safest assumption)

2. **Whole-phase budgeting**: Never partially include a phase - maintains dependency integrity

3. **Active dependency filtering**: Only wait on dependencies actually needed this run

4. **Alphabetical sorting**: Ensures deterministic output

5. **Separate verdict fields**: "blocked_by" vs "skipped_for_budget" kept distinct - different risk types

---

## Usage

The supplied `run_launch_crew` orchestrator calls the three functions:

```python
from main import run_launch_crew

result = run_launch_crew(
	launch_request={
		"launch_id": "product-xyz",
		"needs": ["pricing", "copy", "compliance"],
		"payload": {...}
	},
	specialist_fns={
		"pricing_analyst": pricing_fn,
		"market_copywriter": copy_fn,
		"compliance_reviewer": compliance_fn,
	},
	max_total_consultations=10
)

# Result structure:
# {
#     "plan": [...],              # All planned phases
#     "executed_plan": [...],     # Phases that ran (after budget trim)
#     "findings": {...},          # Specialist findings
#     "verdict": {                # Final verdict
#         "launch_ready": bool,
#         "blocked_by": [...],
#         "skipped_for_budget": [...]
#     }
# }
```

---

## Extensibility

Design supports adding additional specialists with no code changes:

1. Add entry to `SPECIALIST_CAPABILITY` with capability name
2. Add entry to `DEPENDENCY_GRAPH` with dependencies
3. Create persona prompt file
4. `build_run_plan` automatically handles topological sort

Example: Add "localization_reviewer" with dependency on ["copy"]:
```python
SPECIALIST_CAPABILITY = {
	...,
	"localization_reviewer": "localization"
}

DEPENDENCY_GRAPH = {
	...,
	"localization_reviewer": ["market_copywriter"]
}
```

Then `build_run_plan` with needs=["copy", "localization"] produces:
```
Phase 1: ["market_copywriter"]
Phase 2: ["localization_reviewer"]
```

No changes to `build_run_plan` code needed!

---

## Files Modified

✓ `main.py` - Implemented three TODO functions  
✓ `prompts/pricing_analyst_prompt.txt` - Complete persona prompt  
✓ `prompts/copywriter_prompt.txt` - Complete persona prompt  
✓ `prompts/compliance_prompt.txt` - Complete persona prompt  
✓ `prompts/coordinator_prompt.txt` - Complete persona prompt  

---

## Files NOT Modified

✓ `utils/state.py` (types)  
✓ `utils/capabilities.py` (config)  
✓ `utils/execution.py` (phase runner)  
✓ Orchestrator in `main.py` (run_launch_crew, main, build_llm, etc.)  

---

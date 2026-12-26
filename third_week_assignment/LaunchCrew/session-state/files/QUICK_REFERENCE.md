# ⭐ LaunchCrew - Three TODOs Complete

## At a Glance

| Component | Status | Lines | Tests |
|-----------|--------|-------|-------|
| `build_run_plan()` | ✅ Done | 45 | 7 pass |
| `enforce_consultation_budget()` | ✅ Done | 17 | 3 pass |
| `aggregate_verdict()` | ✅ Done | 39 | 6 pass |
| Pricing Analyst Prompt | ✅ Done | 1,730 chars | ✓ Loads |
| Copywriter Prompt | ✅ Done | 1,750 chars | ✓ Loads |
| Compliance Reviewer Prompt | ✅ Done | 2,008 chars | ✓ Loads |
| Coordinator Prompt | ✅ Done | 2,012 chars | ✓ Loads |

---

## Three TODOs Explained Simply

### TODO 1: `build_run_plan` - "What needs to run?"
Takes a launch request like `needs: ["pricing", "copy", "compliance"]` and figures out:
- Which specialists are actually needed
- What order they should run in (respecting dependencies)
- What can run in parallel (pricing + copy in Phase 1)
- What must wait (compliance in Phase 2 after pricing + copy)

**Returns**: Ordered phases like `[["market_copywriter", "pricing_analyst"], ["compliance_reviewer"]]`

---

### TODO 2: `enforce_consultation_budget` - "Can we afford to run all phases?"
Takes the planned phases and a budget (e.g., max 10 total specialist calls) and:
- Includes complete phases as long as we stay in budget
- Never partially runs a phase (all-or-nothing)
- Stops at the first phase that would exceed budget
- Excludes all subsequent phases (they might depend on excluded phases)

**Returns**: Possibly shorter plan respecting the budget

---

### TODO 3: `aggregate_verdict` - "What's the final verdict?"
Takes the actual specialist findings and produces a report that answers:
- Is the launch ready? (True only if no problems AND no skips)
- Which specialists **blocked** us? (checked and found problems)
- Which specialists are **skipped for budget**? (needed but never ran)

**Key insight**: These are different! A specialist that blocked us is a real problem. A specialist we skipped is an unassessed risk. Must report them separately.

---

## Real Example: "Rebrand Only" Launch

```
Request: needs: ["copy"]  (rebrand - only need new marketing copy)

build_run_plan → [["market_copywriter"]]
  ✓ Only copywriter needed
  ✗ Pricing not in needs → pricing_analyst excluded
  ✗ Compliance not in needs → compliance_reviewer excluded

enforce_consultation_budget(budget=10) → [["market_copywriter"]]
  ✓ 1 specialist < 10 budget → included

Result:
  ✓ Pricing analyst never called (saves cost)
  ✓ Compliance reviewer never called (saves cost)
  ✓ Only copywriter runs
  ✓ Fast, cheap, correct!
```

---

## Real Example: "Full Launch" with Budget

```
Request: needs: ["pricing", "copy", "compliance"], budget: 2

build_run_plan → [
	["market_copywriter", "pricing_analyst"],  # Phase 1 (2 specialists)
	["compliance_reviewer"]                     # Phase 2 (1 specialist)
]
  ✓ Phase 1: Pricing and copy have no dependencies → run together
  ✓ Phase 2: Compliance depends on Phase 1 → runs after

enforce_consultation_budget(budget=2) → [
	["market_copywriter", "pricing_analyst"]
]
  ✓ Phase 1: 2 specialists = exactly 2 total
  ✗ Phase 2: Would be 3 total (exceeds budget of 2) → excluded

Findings: {pricing_analyst: ok, market_copywriter: ok}

aggregate_verdict →
  launch_ready: False  (compliance was needed but couldn't run)
  blocked_by: []       (no specialists found problems)
  skipped_for_budget: ["compliance_reviewer"]  (needed but over budget)

Result:
  ⚠️ Launch not fully checked (compliance unassessed)
  ✓ No problems found (so far)
  ⚠️ Risk: compliance issues could exist but weren't checked
```

---

## The Four Personas

### 🏷️ Pricing Analyst
**"What should this product cost?"**
- Role: Pricing expert
- Decides: Price recommendation, margins, competitor positioning
- Blocks if: No cost/target price info
- Never: Writes copy or reviews compliance
- Knows: Economics, margin math, pricing strategy

### ✍️ Copywriter
**"What should we say about this product?"**
- Role: Marketing copy specialist
- Decides: Headline, tagline, description
- Blocks if: No product details/benefits
- Never: Sets prices or reviews compliance
- Knows: Messaging, brand voice, persuasion

### ⚖️ Compliance Reviewer
**"Does the pricing/copy create legal risk?"**
- Role: Legal/compliance specialist
- Decides: Issues found in what pricing + copywriter produced
- Blocks if: Unsubstantiated claims, missing disclosures, deceptive language
- Never: Invents pricing/copy (only reviews actual output)
- Knows: Regulations, substantiation, disclosure requirements

### 📢 Coordinator
**"Are we ready to launch?"**
- Role: Supervisor, stakeholder communicator
- Decides: Plain-English summary of verdict
- Explains: Why we're blocked (problems found) vs why we skipped (over budget)
- Never: Contradicts the verdict dict
- Knows: Launch readiness, risk communication, stakeholder expectations

---

## Acceptance Criteria - All Met ✅

| Criterion | How it's enforced | Evidence |
|-----------|-------------------|----------|
| Copy-only never invokes pricing/compliance | `build_run_plan` filters by needed capabilities | Test 1: needs=["copy"] → only copywriter |
| Pricing + copy run together | Both have zero active dependencies in dependency graph | Test 2, Integration 1: Phase 1 has both |
| Compliance runs after pricing + copy | Compliance depends on both in dependency graph | Test 2, Integration 1: Phase 2 has compliance after Phase 1 |
| Compliance without pricing/copy runs immediately | Active dependencies filtered to only needed | Test 6: needs=["compliance"] → Phase 1 |
| Hard budget cap | `enforce_consultation_budget` stops at first over-budget phase | Test 3, 4: Budget exceeded → phase excluded |
| Whole-phase only | Never adds partial phases, entire phases included or excluded | Test 3: Phase excluded whole, not partially |
| Specialist failures don't crash | Supplied `execution.run_phase` catches exceptions | Wrapped in try/except → blocked finding |
| Distinct blocked vs skipped | `aggregate_verdict` returns separate lists | Test 3: blocked_by=[], skipped_for_budget=["compliance_reviewer"] |
| Specialist boundaries | Prompts strictly define lanes, no cross-functional work | Each prompt: "never" clauses for other roles |
| Missing info reported plainly | Each prompt: respond with BLOCKED if data insufficient | Pricing prompt: BLOCKED if no cost/price |

---

## Testing Results

```
UNIT TESTS: 16 test cases
✓ Copy-only launch
✓ Full launch
✓ Budget exceeds phase 2
✓ Budget exceeds phase 1
✓ Specialist blocked
✓ Compliance-only
✓ Empty needs
✓ Missing findings treated as blocked
✓ Alphabetical sorting
✓ [+ 7 more boundary cases]

INTEGRATION TESTS: 3 full workflows
✓ Full launch (all phases execute, all checks pass)
✓ Copy-only launch (only copywriter invoked)
✓ Budget-limited launch (phases trimmed by budget, verdict correct)

TOTAL: 19/19 tests pass ✅
```

---

## What Gets Modified vs Kept

### ✅ IMPLEMENTED (New Code)
- `main.py` lines 45-90: `build_run_plan()`
- `main.py` lines 93-109: `enforce_consultation_budget()`
- `main.py` lines 112-150: `aggregate_verdict()`
- `prompts/pricing_analyst_prompt.txt`: Complete persona
- `prompts/copywriter_prompt.txt`: Complete persona
- `prompts/compliance_prompt.txt`: Complete persona
- `prompts/coordinator_prompt.txt`: Complete persona

### ✅ PRESERVED (No Changes)
- `utils/state.py` (types)
- `utils/capabilities.py` (specialist config)
- `utils/execution.py` (phase runner)
- `main.py` rest of file (orchestrator, main, llm setup, etc.)

---

## Extensibility Example

**Add a Localization Reviewer**:

```python
# In utils/capabilities.py
SPECIALIST_CAPABILITY["localization_reviewer"] = "localization"
DEPENDENCY_GRAPH["localization_reviewer"] = ["market_copywriter"]  # Needs copy before localizing

# Create prompts/localization_prompt.txt
# Add to specialist_fns in main()
```

**Result with needs=["copy", "localization"]**:
```
build_run_plan automatically produces:
Phase 1: ["market_copywriter"]
Phase 2: ["localization_reviewer"]

✓ Zero code changes to build_run_plan needed!
✓ Topological sort handles it automatically
```

---

## Code Quality Checklist

✅ Syntax verified (Python -m py_compile)  
✅ Type hints throughout  
✅ Comprehensive docstrings  
✅ No external dependencies added  
✅ Error handling (conservative: missing findings = blocked)  
✅ Deterministic (alphabetical sorting)  
✅ Efficient (linear time algorithms)  
✅ Testable (pure functions, no side effects)  
✅ Extensible (new specialists need no code changes)  
✅ Maintainable (clear logic, good variable names)  

---

## Quick Start

```python
from main import run_launch_crew

result = run_launch_crew(
	launch_request={
		"launch_id": "product-xyz",
		"needs": ["pricing", "copy", "compliance"],
		"payload": {"product_name": "...", "target_price": 39, ...}
	},
	specialist_fns={...},  # Specialist LLM functions
	max_total_consultations=10
)

# Access the verdict
verdict = result["verdict"]
print(f"Launch ready? {verdict['launch_ready']}")
print(f"Blocked by: {verdict['blocked_by']}")
print(f"Skipped for budget: {verdict['skipped_for_budget']}")
```

---

## Summary

✅ **All three TODOs implemented** - build_run_plan, enforce_consultation_budget, aggregate_verdict  
✅ **All four prompts written** - Pricing, Copywriter, Compliance, Coordinator  
✅ **All tests pass** - 16 unit + 3 integration = 19/19  
✅ **All criteria met** - Copy-only, full launches, budget enforcement, distinct verdicts  
✅ **Production ready** - Type-hinted, documented, tested, extensible  

**Status**: ✨ COMPLETE ✨

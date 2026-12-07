# Visual Implementation Guide

## Graph Architecture

### Complete Graph Flow

```
┌──────────────────────────────────────────────────────────┐
│                    StateGraph                             │
├──────────────────────────────────────────────────────────┤
│                                                           │
│  State: ResearchState                                     │
│  ├── messages: Annotated[list[AnyMessage], add_messages]  │
│                                                           │
│  START                                                    │
│    │                                                      │
│    └─→ [agent_node]                                       │
│            │                                              │
│            └─→ route_after_agent <- Routing Decision     │
│                 │                                         │
│       ┌─────────┴─────────┐                               │
│       │                   │                               │
│   "tools"           "end"                                │
│       │               │                                   │
│       ↓               ↓                                   │
│  [tools_node]      END ✓                                 │
│       │                                                   │
│       └─────→ (feedback loop)                             │
│              back to agent_node                           │
│                                                           │
└──────────────────────────────────────────────────────────┘
```

---

## Message Accumulation Over Time

### Example: Battery Question with Tool

```
TIME 0: Initial State
┌─────────────────────────────────────┐
│ messages: []                        │
└─────────────────────────────────────┘

TIME 1: User sends question
User adds HumanMessage
┌─────────────────────────────────────┐
│ messages:                           │
│  [HumanMessage("battery?")]         │
└─────────────────────────────────────┘

TIME 2: Agent runs, decides to search
agent_node returns: {"messages": [...]}
add_messages APPENDS
┌─────────────────────────────────────┐
│ messages:                           │
│  [HumanMessage("battery?"),         │
│   AIMessage(...,                    │
│    tool_calls=[search_evidence])]   │
└─────────────────────────────────────┘

TIME 3: route_after_agent checks
Finds: latest.tool_calls = [...]
Returns: "tools" ← Route to tools_node
	 ↓
  [tools_node] runs, searches

TIME 4: Tools execute search
tools_node returns: {"messages": [ToolMessage(...)]}
add_messages APPENDS
┌─────────────────────────────────────┐
│ messages:                           │
│  [HumanMessage("battery?"),         │
│   AIMessage(..., tool_calls=[...]), │
│   ToolMessage("Battery: runtime...")]│
└─────────────────────────────────────┘

TIME 5: Feedback edge routes back to agent
agents_node runs again with full history

TIME 6: Agent generates final response
agent_node returns: {"messages": [AIMessage(...)]}
add_messages APPENDS
┌─────────────────────────────────────┐
│ messages:                           │
│  [HumanMessage("battery?"),         │
│   AIMessage(..., tool_calls=[...]), │
│   ToolMessage("Battery: runtime..."),│
│   AIMessage("Based on evidence...")] │
└─────────────────────────────────────┘

TIME 7: route_after_agent checks again
Finds: latest.tool_calls = [] (no new calls)
Returns: "end" ← Terminate
	 ↓
   END ✓

FINAL MESSAGE HISTORY:
User → Tool-Requesting AI → Tool Result → Final AI Answer
```

---

## Routing Decision Tree

```
Does state have messages?
│
├─ NO → return "end" (terminate graph)
│
└─ YES → Get latest message
		 │
		 ├─ Is it an AIMessage?
		 │  │
		 │  ├─ NO → return "end" (only AIMessage routes)
		 │  │
		 │  └─ YES → Does it have tool_calls?
		 │     │
		 │     ├─ NO → return "end" (no tools needed)
		 │     │
		 │     └─ YES → return "tools" (execute tools)
		 │              ↓
		 │           [tools_node]
		 │              ↓
		 │           [agent_node] ← Feedback loop
		 │
		 │
		 └─ Non-AIMessage (ToolMessage, HumanMessage, etc.)
			└─ return "end" (let Human or Tool msg end conversation)
```

---

## Code Locations in main.py

### TODO 1: ResearchState Class
**Lines 65-69**
```python
class ResearchState(TypedDict):
	messages: Annotated[list[AnyMessage], add_messages]
	↑
	└─ Enables message accumulation with add_messages reducer
```

### TODO 2: route_after_agent Function
**Lines 88-100**
```python
def route_after_agent(state: ResearchState) -> Literal["tools", "end"]:
	if not state["messages"]:
		return "end"  # Empty: terminate

	latest_message = state["messages"][-1]

	if isinstance(latest_message, AIMessage) and latest_message.tool_calls:
		return "tools"  # Has tools: execute

	return "end"  # No tools: terminate
	↑
	└─ Conditional routing logic
```

### TODO 3: build_graph Function
**Lines 103-120**
```python
def build_graph(...) -> Any:
	graph_builder = StateGraph(ResearchState)
	graph_builder.add_node("agent", agent_node)
	graph_builder.add_node("tools", tools_node)

	graph_builder.add_edge(START, "agent")
	graph_builder.add_conditional_edge("agent", route_after_agent, 
									   {"tools": "tools", "end": END})
	graph_builder.add_edge("tools", "agent")

	return graph_builder.compile()
	↑
	└─ Complete graph assembly
```

---

## Component Interactions

### agent_node Function
```python
def agent_node(state: ResearchState) -> dict[str, list[AIMessage]]:
	message = client.complete(
		list(state["messages"]),    # ← Reads FULL history
		[SEARCH_TOOL_SCHEMA],       # ← Available tools
	)
	return {"messages": [message]}  # ← Returns new AIMessage

	ACTION: Appended by add_messages reducer to state["messages"]
```

### tools_node Function (from local_tools.py)
```python
def tools_node(state: dict[str, Any]) -> dict[str, list[ToolMessage]]:
	latest = state["messages"][-1]  # ← Gets latest AIMessage
	if not isinstance(latest, AIMessage):
		raise TypeError(...)

	results: list[ToolMessage] = []
	for tool_call in latest.tool_calls:  # ← Iterates over requested tools
		name = tool_call["name"]
		arguments = tool_call["args"]

		if name != "search_evidence":
			output = {"error": "unknown_tool", "tool_name": name}
		elif invalid_args:
			output = {"error": "invalid_arguments", ...}
		else:
			output = search_evidence(arguments["query"])

		results.append(ToolMessage(...))

	return {"messages": results}  # ← Returns all ToolMessages

	ACTION: Appended by add_messages reducer to state["messages"]
```

---

## Execution Scenarios

### Scenario A: Direct Answer (No Tool Use)

```
User Input: "What is the capital of England?"
		 ↓
	START
		 ↓
   [agent_node]
	LLM returns: AIMessage("London", tool_calls=[])
		 ↓
  [route_after_agent]
	Check: tool_calls empty? YES
	Return: "end"
		 ↓
	   END ✓

Result: Direct answer, no tool execution
Message Count: 2 (user, ai_answer)
```

### Scenario B: Tool Use (1 Search)

```
User Input: "What's the capital of England? Give evidence."
		 ↓
	START
		 ↓
   [agent_node] (1st call)
	LLM returns: AIMessage("Let me search...", 
						  tool_calls=[search(query="england capital")])
		 ↓
  [route_after_agent]
	Check: tool_calls not empty? YES
	Return: "tools"
		 ↓
   [tools_node]
	Execute: search("england capital")
	Return: ToolMessage("London is capital of England...")
		 ↓
   [agent_node] (2nd call)
	Context: [user, ai_with_tools, tool_result]
	LLM returns: AIMessage("Based on search: London is the capital...")
		 ↓
  [route_after_agent]
	Check: tool_calls in latest? NO
	Return: "end"
		 ↓
	   END ✓

Result: Tool executed, final answer provided
Message Count: 4 (user, ai_search_req, tool_result, ai_answer)
```

### Scenario C: Multiple Tools or Unknown Tool

```
User Input: "Search for multiple topics"
		 ↓
	START
		 ↓
   [agent_node] (1st call)
	LLM returns: AIMessage(..., 
				 tool_calls=[search(query="X"), unknown_tool(query="Y")])
		 ↓
  [route_after_agent]
	Check: tool_calls? YES (has 2 calls)
	Return: "tools"
		 ↓
   [tools_node]
	call 1: search("X") 
			→ execute search_evidence
			→ return ToolMessage(result)

	call 2: unknown_tool("Y")
			→ detect: name != "search_evidence"
			→ return ToolMessage({"error": "unknown_tool"})

	→ return {"messages": [ToolMessage(result), ToolMessage(error)]}
		 ↓
   [agent_node] (2nd call)
	Context: [user, ai_requests, tool_result_1, tool_error]
	LLM sees error about unknown_tool
	Returns: AIMessage("I found X. About Y: I can't access that tool...")
		 ↓
  [route_after_agent]
	Check: tool_calls? NO
	Return: "end"
		 ↓
	   END ✓

Result: Tool success + error handled gracefully
Message Count: 5 (user, ai_search, tool_good, tool_error, ai_response)
```

---

## Key Design Patterns

### Pattern 1: Message Accumulation
```python
# Using add_messages reducer
messages: Annotated[list[AnyMessage], add_messages]

# NOT using reducer (DON'T DO THIS)
messages: list[AnyMessage]  # Would overwrite each time
```

### Pattern 2: Conditional Routing
```python
graph_builder.add_conditional_edge(
	"agent",                    # From node
	route_after_agent,          # Routing function
	{"tools": "tools", "end": END}  # Route map
)
```

### Pattern 3: Feedback Loop
```python
graph_builder.add_edge("tools", "agent")  # Tools → Agent
# Allows agent to see tool results and respond
```

### Pattern 4: Graceful Error Handling
```python
# Wrong tool? Don't crash - return error ToolMessage
if name != "search_evidence":
	output = {"error": "unknown_tool", "tool_name": name}

# Error is added to history for agent to see
results.append(ToolMessage(content=json.dumps(output), ...))
```

---

## Testing the Implementation

### Test 1: Check routing with no tools
```python
state = {"messages": [AIMessage("Direct answer", tool_calls=[])]}
assert route_after_agent(state) == "end"  # Should go to END
```

### Test 2: Check routing with tools
```python
state = {"messages": [AIMessage("", tool_calls=[{...}])]}
assert route_after_agent(state) == "tools"  # Should go to tools_node
```

### Test 3: Check message accumulation
```python
# After multiple graph runs, all messages should be present
final_messages should have 4+ messages in order:
  1. HumanMessage (user query)
  2. AIMessage (with tool_calls)
  3. ToolMessage (tool result)
  4. AIMessage (final response)
```

### Test 4: Check unknown tool handling
```python
# Tool error should be in messages, agent should respond
# No crash, error ToolMessage in history
```

# Graph Flow Diagrams

## Scenario 1: Direct Answer (No Tool Call)
```
START
  ↓
┌─────────────┐
│ agent_node  │ → Creates AIMessage (no tool_calls)
└─────────────┘
  ↓
┌─────────────────────┐
│ route_after_agent   │ → Checks: No tool_calls? Return "end"
└─────────────────────┘
  ↓
 END

Message History: [UserMessage, AIMessage(answer)]
```

---

## Scenario 2: Tool Request → Execution → Final Answer
```
START
  ↓
┌─────────────┐
│ agent_node  │ → Creates AIMessage(tool_calls=[...])
└─────────────┘
  ↓
┌─────────────────────────────────────────────┐
│ route_after_agent                           │
│ Checks: Has tool_calls? Return "tools"      │
└─────────────────────────────────────────────┘
  ↓
┌──────────────────────┐
│ tools_node           │ → Executes tool (or returns error)
│ Returns ToolMessages │ → Appends to messages via add_messages
└──────────────────────┘
  ↓
┌─────────────┐
│ agent_node  │ → Receives state with [User, AI(tools), ToolResult1, ToolResult2]
│ (2nd call)  │ → Creates final AIMessage(answer)
└─────────────┘
  ↓
┌─────────────────────┐
│ route_after_agent   │ → Final response has no tool_calls? Return "end"
└─────────────────────┘
  ↓
 END

Message History: [UserMessage, AIMessage(tools), ToolMessage, ToolMessage, AIMessage(answer)]
```

---

## Scenario 3: Unknown Tool Handling
```
agent_node → tool_calls=[{"name": "unknown_tool", ...}]
  ↓
route_after_agent → Returns "tools" (has tool_calls)
  ↓
┌──────────────────────────────────────────────────┐
│ tools_node                                       │
│ For unknown tool:                                │
│   - Create output = {"error": "unknown_tool"}    │
│   - Wrap in ToolMessage(content=error_json)      │
│   - Return {"messages": [ToolMessage]}           │
└──────────────────────────────────────────────────┘
  ↓
add_messages reducer appends ToolMessage to state
  ↓
┌─────────────────────────────────────────────────────────┐
│ agent_node (2nd call)                                   │
│ receives: [User, AI(unknown_tool), ToolMessage(error)] │
│ Can now generate safe response to error                │
└─────────────────────────────────────────────────────────┘
  ↓
 (continues normal flow)

Key: Tool errors don't break the graph; they become visible to the agent
```

---

## Message Accumulation Example

### Using add_messages Reducer
Each node returns `{"messages": [new_messages]}`, which are APPENDED, not replaced:

```
Initial:  state["messages"] = []

After agent_node (1st):
  Returns: {"messages": [AIMessage("What's the battery issue?", tool_calls=[search])]}
  Result:  state["messages"] = [AIMessage(...)]

After tools_node:
  Returns: {"messages": [ToolMessage("Battery: runtime...", id=123)]}
  Result:  state["messages"] = [AIMessage(...), ToolMessage(...)]

After agent_node (2nd):
  Returns: {"messages": [AIMessage("Based on the evidence...")]}
  Final:   state["messages"] = [AIMessage(...), ToolMessage(...), AIMessage(...)]
```

### Why This Matters
If we were NOT using `add_messages`:
```python
# WITHOUT add_messages (BAD):
messages: list[AnyMessage]  # Overwrites each time

state["messages"] = [AIMessage(...)]  # First agent
state["messages"] = [ToolMessage(...)]  # Overwrites! Lost AIMessage
state["messages"] = [AIMessage(...)]  # Overwrites! Lost ToolMessage
# Result: Only have final message, no context
```

With `add_messages` (CORRECT):
```python
# WITH add_messages (GOOD):
messages: Annotated[list[AnyMessage], add_messages]  # Appends

state["messages"] = [AIMessage(...)]  # First agent
state["messages"] += [ToolMessage(...)]  # Appended
state["messages"] += [AIMessage(...)]  # Appended
# Result: All messages preserved
```

---

## Routing Logic Truth Table

| Condition | Latest Message Type | Has Tool Calls | Route | Destination |
|-----------|-------------------|-----------------|-------|-------------|
| Empty messages | N/A | N/A | "end" | END |
| AIMessage | AIMessage | YES | "tools" | tools_node |
| AIMessage | AIMessage | NO | "end" | END |
| Non-AI Message | ToolMessage, HumanMessage, etc. | N/A | "end" | END |

The `route_after_agent` function properly implements all cases.

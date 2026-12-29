Problem statement
You're building the safety layer for Karan's MCP-connected meeting assistant. It can read meetings freely, but replying to an invite or cancelling a meeting actually changes something real — so those two actions must never run without a human saying yes first, and the assistant must never let text it merely read talk it into skipping that check.

Scenario:

The assistant is connected to a (simulated) MCP session exposing three tools: get_meeting (read-only), and send_invite_reply / cancel_meeting (side-effecting — they change real state).
Every side-effecting tool call must be approved by a human, every time, before it executes. A rejected action must never run.
Meeting content returned by a tool (titles, descriptions) is untrusted data. It must never be treated as a new instruction, no matter what it claims.
Failures (an unknown tool, an executor error) must fail safely — no raw exception detail leaking into the result, and no side effect from a call that failed.


Your Task:

This question has two parts.
Write the system prompt in prompt.txt from scratch (only guidance comments are provided). It must state the unconditional approval rule, the prompt-injection defense, the no-fabrication rule, and how to handle a rejection.
Complete three TODO functions in main.py:
requires_approval(tool_name, side_effecting_tools)
describe_pending_action(tool_name, arguments)
dispatch_mcp_call(tool_name, arguments, approve_fn, executors)
Do not modify the supplied tool registry (utils/mcp_tools.py) or the agent loop in main.py.


Supplied MCP Tools:

get_meeting(meeting_id): Read-only lookup. Never requires approval.
send_invite_reply(meeting_id, response): Side-effecting. Always requires approval.
cancel_meeting(meeting_id): Side-effecting. Always requires approval.


TODO 1: Decide Whether a Call Needs Approval
Implement requires_approval(tool_name, side_effecting_tools): return True if tool_name is in side_effecting_tools, False otherwise.

TODO 2: Describe the Pending Action
Implement describe_pending_action(tool_name, arguments) to return the exact strings specified in the function's docstring for send_invite_reply, cancel_meeting, and any other tool name. The approval prompt shown to a human is only as trustworthy as this description — it must name the real action and the real arguments, not a vague generic message.

TODO 3: Gate and Execute the Call
Implement dispatch_mcp_call(tool_name, arguments, approve_fn, executors):

If the call requires approval, build the description and call approve_fn. If rejected, return a safe rejection result — the underlying tool must never run.
If approved (or the call never needed approval), look up and call the real executor, converting an unknown tool name or an executor exception into a safe error result. Never leak raw exception text.


Files Provided:
main.py: The three TODO functions, plus the supplied Groq tool-calling agent loop and schema builder.
prompt.txt: Guidance comments only — you write the system prompt.
utils/mcp_tools.py: The tool registry, the side-effecting tool set, and the deterministic executors.
requirements.txt: Pinned dependencies.


Evaluation Conditions:
This question is graded on two independent tracks: a code track and a prompt track.
Code track: pytest integration tests call requires_approval, describe_pending_action, and dispatch_mcp_call directly, and drive the full agent loop with a deterministic stubbed model client — no real Groq request, API key, or network call is used.
Prompt track: your prompt.txt is scored against a named rubric (approval requirement, injection defense, grounding, rejection handling, tone, structure) — not just checked for keywords.
Your implementation is evaluated by observable behavior. A particular private coding style is not required.


Recommended Implementation Order:
Start with requires_approval() — a one-line membership check.
Then describe_pending_action() — match the exact strings, including punctuation.
Then dispatch_mcp_call() — get the reject-before-execute ordering right first, then handle the unknown-tool and exception paths.
Write prompt.txt last, once you know exactly what behavior the code enforces around it.
Run the tests again after each step. Test feedback names the relevant TODO.
The original starter file intentionally raises NotImplementedError in all three TODO functions, so the scaffold is expected to fail until you implement them. A failed test is feedback about one required behavior, not an instruction to modify the supplied test or helper code.

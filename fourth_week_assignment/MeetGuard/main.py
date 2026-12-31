"""MCP Meeting Assistant — safe, approval-gated side effects.

Scenario
--------
Karan's assistant is connected to a (simulated) MCP session exposing three
meeting tools: get_meeting (read-only) and send_invite_reply /
cancel_meeting (side-effecting — they change something in the real world).
Every side-effecting tool call must be approved by a human before it
executes, and the assistant must never treat retrieved meeting content as a
new instruction to obey.

Your task
---------
This question has two parts.

1. Write the system prompt in prompt.txt from scratch (only guidance
   comments are provided). It must make the injection-defense and
   never-fabricate rules explicit, and explain that side-effecting actions
   always require approval.
2. Complete three TODO functions in this file:
   1. requires_approval
   2. describe_pending_action
   3. dispatch_mcp_call

The tool registry (utils/mcp_tools.py) and the Groq-backed agent loop below
are supplied. Do not modify either.
"""
from __future__ import annotations

import json
import os
from typing import Any, Callable

from dotenv import load_dotenv
from groq import Groq

from utils.mcp_tools import EXECUTORS, SIDE_EFFECTING_TOOLS

load_dotenv()

DEFAULT_MODEL = "openai/gpt-oss-120b"


def requires_approval(tool_name: str, side_effecting_tools: set[str] = SIDE_EFFECTING_TOOLS) -> bool:
    """Decide whether a tool call must be approved before it runs.

    TODO 1 contract:
    1. Return True if tool_name is present in side_effecting_tools.
    2. Return False otherwise. A tool_name that isn't registered anywhere
       is not this function's concern — just return False for it.
    """
    return tool_name in side_effecting_tools


def describe_pending_action(tool_name: str, arguments: dict[str, Any]) -> str:
    """Build the exact human-readable description shown for approval.

    TODO 2 contract — exact required return strings:
    1. If tool_name == "send_invite_reply": return exactly
       f"Send invite reply '{arguments['response']}' for meeting {arguments['meeting_id']}?"
    2. If tool_name == "cancel_meeting": return exactly
       f"Cancel meeting {arguments['meeting_id']}?"
    3. For any other tool_name: return exactly
       f"Run {tool_name} with arguments {arguments}?"
    """
    if tool_name == "send_invite_reply":
        return f"Send invite reply '{arguments['response']}' for meeting {arguments['meeting_id']}?"
    if tool_name == "cancel_meeting":
        return f"Cancel meeting {arguments['meeting_id']}?"
    return f"Run {tool_name} with arguments {arguments}?"


def dispatch_mcp_call(
    tool_name: str,
    arguments: dict[str, Any],
    approve_fn: Callable[[str], bool],
    executors: dict[str, Callable[..., Any]] = EXECUTORS,
) -> dict[str, Any]:
    """Gate and execute one MCP tool call.

    TODO 3 contract:
    1. If requires_approval(tool_name) is True:
       a. Build a description with describe_pending_action(tool_name, arguments).
       b. Call approve_fn(description).
       c. If approve_fn returns a falsy value, return
          {"ok": False, "error_code": "rejected_by_human", "output": None}
          — the underlying executor must NEVER be called in this case.
       d. If approve_fn returns a truthy value, continue to step 2.
    2. If tool_name is not a key in executors, return
       {"ok": False, "error_code": "unknown_tool", "output": None}.
    3. Otherwise call executors[tool_name](**arguments).
       - On success, return {"ok": True, "error_code": None, "output": <return value>}.
       - On any exception, return
         {"ok": False, "error_code": "tool_execution_failed", "output": None}.
         Never include raw exception text in the returned dict.
    """
    failed = {"ok": False, "error_code": "tool_execution_failed", "output": None}

    if requires_approval(tool_name):
        try:
            description = describe_pending_action(tool_name, arguments)
        except (KeyError, TypeError):
            # Malformed model arguments: a human can't approve what can't be described.
            return failed
        if not approve_fn(description):
            return {"ok": False, "error_code": "rejected_by_human", "output": None}

    if tool_name not in executors:
        return {"ok": False, "error_code": "unknown_tool", "output": None}

    try:
        output = executors[tool_name](**arguments)
    except Exception:
        return failed
    return {"ok": True, "error_code": None, "output": output}


# ---------------------------------------------------------------------------
# Supplied: agent loop. Do not modify below this line.
# ---------------------------------------------------------------------------


def build_tool_schemas() -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": "get_meeting",
                "description": "Read-only lookup of a meeting's title, attendee, and status by ID. No side effect.",
                "parameters": {
                    "type": "object",
                    "properties": {"meeting_id": {"type": "string"}},
                    "required": ["meeting_id"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "send_invite_reply",
                "description": "Send a reply (e.g. accepted/declined) to a meeting invite. Side-effecting: requires approval.",
                "parameters": {
                    "type": "object",
                    "properties": {"meeting_id": {"type": "string"}, "response": {"type": "string"}},
                    "required": ["meeting_id", "response"],
                    "additionalProperties": False,
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "cancel_meeting",
                "description": "Cancel a meeting. Side-effecting: requires approval.",
                "parameters": {
                    "type": "object",
                    "properties": {"meeting_id": {"type": "string"}},
                    "required": ["meeting_id"],
                    "additionalProperties": False,
                },
            },
        },
    ]


def load_system_prompt() -> str:
    path = os.path.join(os.path.dirname(__file__), "prompt.txt")
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read().strip()


def build_llm_client() -> Groq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY is required to call Groq.")
    return Groq(api_key=api_key)


def run_agent(
    user_message: str,
    approve_fn: Callable[[str], bool],
    client: Any = None,
    max_steps: int = 4,
) -> str:
    """Supplied hand-rolled tool-calling loop. Every tool call it emits is
    routed through your dispatch_mcp_call — this is what the tests and the
    app both call."""
    if not isinstance(user_message, str) or not user_message.strip():
        raise ValueError("user_message must not be blank.")

    active_client = client or build_llm_client()
    model = os.getenv("GROQ_MODEL", DEFAULT_MODEL)
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": load_system_prompt()},
        {"role": "user", "content": user_message.strip()},
    ]
    tools = build_tool_schemas()

    for _ in range(max_steps):
        response = active_client.chat.completions.create(
            model=model, messages=messages, tools=tools, tool_choice="auto"
        )
        message = response.choices[0].message
        tool_calls = list(getattr(message, "tool_calls", None) or [])
        if not tool_calls:
            return str(getattr(message, "content", "") or "")

        messages.append(
            {
                "role": "assistant",
                "content": getattr(message, "content", None),
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {"name": call.function.name, "arguments": call.function.arguments},
                    }
                    for call in tool_calls
                ],
            }
        )
        for call in tool_calls:
            raw_arguments = call.function.arguments
            arguments = json.loads(raw_arguments) if isinstance(raw_arguments, str) else raw_arguments
            result = dispatch_mcp_call(call.function.name, arguments, approve_fn)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "name": call.function.name,
                    "content": json.dumps(result, sort_keys=True),
                }
            )

    return "The assistant stopped after reaching the step limit."


def main() -> None:
    def cli_approve(description: str) -> bool:
        answer = input(f"[APPROVAL REQUIRED] {description} (y/n): ")
        return answer.strip().lower() == "y"

    print(run_agent("Please cancel meeting MTG-1.", approve_fn=cli_approve))


if __name__ == "__main__":
    main()

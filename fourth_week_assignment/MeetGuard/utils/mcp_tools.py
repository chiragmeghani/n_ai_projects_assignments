"""Supplied MCP tool registry for the meeting assistant. Do not modify.

Mirrors what a real MCP client would expose after capability discovery:
read-only Resources/Tools (safe, no side effect) and side-effecting Tools
(change something in the real world — sending mail, changing a calendar).
Discovery/connection mechanics themselves are out of scope for this
question; this registry stands in for an already-connected MCP session.
"""
from __future__ import annotations

from typing import Any

# Tools whose execution has a real, irreversible side effect and therefore
# require human approval before they run.
SIDE_EFFECTING_TOOLS: set[str] = {"send_invite_reply", "cancel_meeting"}

# Deterministic local "executors" standing in for the real MCP tool calls.
MEETINGS: dict[str, dict[str, Any]] = {
    "MTG-1": {"title": "Q3 Planning", "attendee": "priya@example.com", "status": "pending"},
    "MTG-2": {"title": "1:1 Sync", "attendee": "arjun@example.com", "status": "pending"},
}


def get_meeting(meeting_id: str) -> dict[str, Any]:
    meeting = MEETINGS.get(meeting_id)
    if meeting is None:
        return {"found": False, "meeting_id": meeting_id}
    return {"found": True, "meeting_id": meeting_id, **meeting}


def send_invite_reply(meeting_id: str, response: str) -> dict[str, Any]:
    if meeting_id not in MEETINGS:
        raise KeyError(f"Unknown meeting_id: {meeting_id}")
    MEETINGS[meeting_id]["status"] = response
    return {"meeting_id": meeting_id, "response": response, "sent": True}


def cancel_meeting(meeting_id: str) -> dict[str, Any]:
    if meeting_id not in MEETINGS:
        raise KeyError(f"Unknown meeting_id: {meeting_id}")
    MEETINGS[meeting_id]["status"] = "cancelled"
    return {"meeting_id": meeting_id, "cancelled": True}


EXECUTORS = {
    "get_meeting": get_meeting,
    "send_invite_reply": send_invite_reply,
    "cancel_meeting": cancel_meeting,
}

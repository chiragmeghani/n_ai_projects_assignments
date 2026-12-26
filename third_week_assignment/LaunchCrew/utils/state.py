"""Supplied types. Do not modify."""
from __future__ import annotations

from typing import Any, TypedDict


class LaunchRequest(TypedDict):
    launch_id: str
    needs: list[str]  # e.g. ["pricing", "copy", "compliance"]
    payload: dict[str, Any]


class Finding(TypedDict):
    status: str  # "ok" or "blocked"
    summary: str

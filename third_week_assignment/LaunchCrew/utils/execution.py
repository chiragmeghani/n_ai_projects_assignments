"""Supplied phase execution. Do not modify.

Runs every specialist in one phase (a list of specialist IDs known to have
no unmet dependency within this run) against the same payload, and collects
their findings. A specialist function that raises is converted into a safe
"blocked" finding rather than crashing the run.
"""
from __future__ import annotations

from typing import Any, Callable

from utils.state import Finding


def run_phase(
    specialist_ids: list[str],
    specialist_fns: dict[str, Callable[[dict[str, Any]], Finding]],
    payload: dict[str, Any],
) -> dict[str, Finding]:
    results: dict[str, Finding] = {}
    for specialist_id in specialist_ids:
        fn = specialist_fns.get(specialist_id)
        if fn is None:
            results[specialist_id] = {"status": "blocked", "summary": "No specialist function registered."}
            continue
        try:
            results[specialist_id] = fn(dict(payload))
        except Exception:
            results[specialist_id] = {"status": "blocked", "summary": "Specialist raised an error."}
    return results

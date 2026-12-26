"""Supplied crew configuration. Do not modify.

SPECIALIST_CAPABILITY maps each specialist to the single launch "need" it
covers. DEPENDENCY_GRAPH maps each specialist to the specialists whose
findings it needs to see before it can meaningfully run, when those
dependencies are also part of the current launch's needs. A dependency that
isn't needed for this particular launch is not waited on.
"""
from __future__ import annotations

SPECIALIST_CAPABILITY: dict[str, str] = {
    "pricing_analyst": "pricing",
    "market_copywriter": "copy",
    "compliance_reviewer": "compliance",
}

DEPENDENCY_GRAPH: dict[str, list[str]] = {
    "pricing_analyst": [],
    "market_copywriter": [],
    "compliance_reviewer": ["pricing_analyst", "market_copywriter"],
}

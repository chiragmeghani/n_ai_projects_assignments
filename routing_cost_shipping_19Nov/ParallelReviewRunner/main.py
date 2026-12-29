"""Bounded Parallel Review Runner.

Independent release checks should overlap without exceeding capacity. Complete
only run_one_reviewer and run_reviews.

Reviewer and normalized result types, deterministic async callables, timing
probes, and a Groq-compatible async reviewer are supplied. Pytest uses local
callables and makes no provider or network call.

Required behavior:
- timeout must be a positive int or float, excluding booleans.
- max_concurrency must be a positive non-boolean integer.
- run_one_reviewer applies asyncio timeout and returns COMPLETED, TIMED_OUT, or
  FAILED without exposing raw exception text.
- run_reviews runs independent reviewers concurrently under the supplied
  maximum concurrency.
- A slow or failing reviewer must not discard successful results.
- Return results in original reviewer order, regardless of completion order.
- An empty reviewer sequence returns immediately.

Not required: model selection, caching, routing, cost calculation, real model
calls during evaluation, or deployment.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import Any

from utils.models import InvalidRunConfigError, ReviewResult, ReviewStatus, Reviewer


def _validate_timeout(timeout: float) -> None:
    # bool is a subclass of int; "not timeout > 0" also rejects NaN.
    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not timeout > 0
    ):
        raise InvalidRunConfigError("timeout must be a positive int or float")


async def run_one_reviewer(
    reviewer: Reviewer,
    payload: dict[str, Any],
    timeout: float,
) -> ReviewResult:
    _validate_timeout(timeout)

    try:
        output = await asyncio.wait_for(reviewer.review(dict(payload)), timeout)
    except asyncio.TimeoutError:
        return ReviewResult(
            reviewer_id=reviewer.id,
            status=ReviewStatus.TIMED_OUT,
            output=None,
            error="review_timed_out",
        )
    except Exception:
        return ReviewResult(
            reviewer_id=reviewer.id,
            status=ReviewStatus.FAILED,
            output=None,
            error="review_failed",
        )

    return ReviewResult(
        reviewer_id=reviewer.id,
        status=ReviewStatus.COMPLETED,
        output=output,
        error=None,
    )


async def run_reviews(
    reviewers: Sequence[Reviewer],
    payload: dict[str, Any],
    timeout: float,
    max_concurrency: int,
) -> list[ReviewResult]:
    _validate_timeout(timeout)
    if (
        isinstance(max_concurrency, bool)
        or not isinstance(max_concurrency, int)
        or max_concurrency <= 0
    ):
        raise InvalidRunConfigError("max_concurrency must be a positive int")

    if not reviewers:
        return []

    semaphore = asyncio.Semaphore(max_concurrency)

    async def run_bounded(reviewer: Reviewer) -> ReviewResult:
        # Acquire first so time spent queued does not count against the timeout.
        async with semaphore:
            return await run_one_reviewer(reviewer, payload, timeout)

    # gather returns results in input order, not completion order.
    return list(await asyncio.gather(*(run_bounded(r) for r in reviewers)))

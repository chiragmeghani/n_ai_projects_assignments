from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from enum import Enum
from typing import Any


class InvalidRunConfigError(ValueError):
    pass


class ReviewStatus(str, Enum):
    COMPLETED = "completed"
    TIMED_OUT = "timed_out"
    FAILED = "failed"


@dataclass(frozen=True)
class Reviewer:
    id: str
    review: Callable[[dict[str, Any]], Awaitable[Any]]


@dataclass(frozen=True)
class ReviewResult:
    reviewer_id: str
    status: ReviewStatus
    output: Any | None
    error: str | None

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class InvalidStepLimitError(ValueError):
    pass


class RunStatus(str, Enum):
    COMPLETED = "completed"
    LIMIT_REACHED = "limit_reached"


@dataclass(frozen=True)
class UserMessage:
    content: str


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class AssistantMessage:
    content: str = ""
    tool_calls: tuple[ToolCall, ...] = ()


@dataclass(frozen=True)
class EvidenceChunk:
    chunk_id: str
    content: str


@dataclass(frozen=True)
class SearchEvidence:
    query: str
    chunks: tuple[EvidenceChunk, ...]


@dataclass(frozen=True)
class ToolResultMessage:
    tool_call_id: str
    name: str
    evidence: SearchEvidence | None
    error: str | None

    @classmethod
    def invalid(cls, tool_call: ToolCall) -> ToolResultMessage:
        return cls(
            tool_call_id=tool_call.id,
            name=tool_call.name,
            evidence=None,
            error="invalid_search_call"
        )

    @classmethod
    def from_evidence(cls, tool_call: ToolCall, evidence: SearchEvidence) -> ToolResultMessage:
        return cls(
            tool_call_id=tool_call.id,
            name=tool_call.name,
            evidence=evidence,
            error=None
        )


@dataclass(frozen=True)
class EvidenceTrace:
    query: str
    chunk_ids: tuple[str, ...]


@dataclass(frozen=True)
class RetrievalRunResult:
    status: RunStatus
    answer: str | None
    evidence: tuple[EvidenceTrace, ...]
    messages: tuple[Any, ...]
    model_steps: int

    @classmethod
    def completed(cls, answer: str, evidence: tuple[EvidenceTrace, ...], messages: tuple[Any, ...], model_steps: int) -> RetrievalRunResult:
        return cls(
            status=RunStatus.COMPLETED,
            answer=answer,
            evidence=evidence,
            messages=messages,
            model_steps=model_steps
        )

    @classmethod
    def limit_reached(cls, evidence: tuple[EvidenceTrace, ...], messages: tuple[Any, ...], model_steps: int) -> RetrievalRunResult:
        return cls(
            status=RunStatus.LIMIT_REACHED,
            answer=None,
            evidence=evidence,
            messages=messages,
            model_steps=model_steps
        )


def validate_max_steps(max_steps: int) -> int:
    """Validate max_steps as a positive non-boolean integer.

    Raises InvalidStepLimitError if max_steps is not a positive integer or if it's a boolean.
    """
    if isinstance(max_steps, bool):
        raise InvalidStepLimitError("max_steps must be a positive non-boolean integer")
    if not isinstance(max_steps, int):
        raise InvalidStepLimitError("max_steps must be a positive non-boolean integer")
    if max_steps <= 0:
        raise InvalidStepLimitError("max_steps must be a positive non-boolean integer")
    return max_steps


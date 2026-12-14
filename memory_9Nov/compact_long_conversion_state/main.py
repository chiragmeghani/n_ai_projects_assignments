"""Compact Long Conversation State.

Scenario
--------
A study assistant has a growing conversation history. It must summarize older
messages while retaining recent turns and structured learner state exactly.

Complete only these TODOs:
1. select_messages_to_compact
2. build_summary_input
3. compact_memory

The state records, summary-input type, validation errors, limits, and a
Groq-compatible summarizer are supplied. Pytest uses a mocked summarizer, so it
requires no API key or network access.

Required behavior
-----------------
- threshold and keep_recent must be positive non-boolean integers, with
  keep_recent no greater than threshold. Otherwise raise InvalidLimitError.
- Compact only when the message count is greater than threshold.
- Select every message except the exact latest keep_recent messages.
- SummaryInput must keep an existing nonblank summary separately from the
  ordered older messages. A blank existing summary becomes None.
- compact_memory calls the summarizer once only when compaction is needed.
- The returned state contains the new single SummaryRecord and exact recent
  message tail. Preferences and unresolved tasks remain unchanged.
- Do not mutate the input state, its message list, preferences, or tasks.
- Raise InvalidSummaryError if the summarizer does not return nonblank text.

Not required: writing a summarization prompt, judging summary prose, counting
tokens, implementing persistence, calling a real model during evaluation, or
building an interface.
"""

from __future__ import annotations

from collections.abc import Iterable

from utils.models import (
    InvalidLimitError,
    InvalidSummaryError,
    MemoryState,
    MessageRecord,
    SummaryInput,
    SummaryRecord,
)


def select_messages_to_compact(
    state: MemoryState,
    threshold: int,
    keep_recent: int,
) -> tuple[MessageRecord, ...]:
    """Select the ordered older messages only when compaction is required."""
    # TODO 1: Validate both limits as positive non-boolean integers and require
    # keep_recent <= threshold. Compact only above the threshold, returning the
    # ordered prefix before the exact most-recent keep_recent messages.

    # Validate that threshold and keep_recent are integers (not booleans)
    if isinstance(threshold, bool) or isinstance(keep_recent, bool):
        raise InvalidLimitError(
            "threshold and keep_recent must be integers, not booleans"
        )

    # Validate that both are positive integers
    if not isinstance(threshold, int) or threshold <= 0:
        raise InvalidLimitError("threshold must be a positive integer")
    if not isinstance(keep_recent, int) or keep_recent <= 0:
        raise InvalidLimitError("keep_recent must be a positive integer")

    # Validate that keep_recent <= threshold
    if keep_recent > threshold:
        raise InvalidLimitError("keep_recent must not be greater than threshold")

    # Only compact when message count is greater than threshold
    if len(state.messages) <= threshold:
        # No compaction needed
        return ()

    # Return all messages except the latest keep_recent
    # e.g., 7 messages, keep_recent=2 -> return messages[:5]
    cutoff_index = len(state.messages) - keep_recent
    return state.messages[:cutoff_index]


def build_summary_input(
    existing_summary: SummaryRecord | None,
    older_messages: Iterable[MessageRecord],
) -> SummaryInput:
    """Build one non-nested input for the supplied summarizer."""
    # TODO 2: Return SummaryInput with the older messages as an ordered tuple.
    # Keep nonblank existing summary text in its separate field, and use None
    # when no summary exists or its text is blank.

    # Extract summary text if it exists and is nonblank
    summary_text = None
    if existing_summary is not None:
        # Check if the content is nonblank (not empty or whitespace-only)
        if existing_summary.content.strip():
            summary_text = existing_summary.content

    # Convert older_messages to ordered tuple
    older_messages_tuple = tuple(older_messages)

    return SummaryInput(
        existing_summary=summary_text,
        older_messages=older_messages_tuple,
    )


def compact_memory(
    state: MemoryState,
    summarizer,
    threshold: int,
    keep_recent: int,
) -> MemoryState:
    """Compact older messages without changing caller-owned state."""
    # TODO 3: If no compaction is needed, return an equivalent safe copy without
    # calling summarizer. Otherwise call it exactly once, reject blank output,
    # and return one new SummaryRecord plus the exact recent tail. Copy all
    # structured fields so the caller's state cannot be mutated.

    # Select messages to compact
    older_messages = select_messages_to_compact(state, threshold, keep_recent)

    # If no compaction is needed, return a safe copy of the state
    if not older_messages:
        return state
        # return MemoryState(
        #     messages=(*state.messages,),  # Safe copy - creates new tuple
        #     summary=state.summary,
        #     preferences=dict(state.preferences),  # Safe copy
        #     unresolved_tasks=(*state.unresolved_tasks,),  # Safe copy - creates new tuple
        # )

    # Build summary input
    summary_input = build_summary_input(state.summary, older_messages)

    # Call summarizer exactly once
    summary_text = summarizer(summary_input)

    # Validate that the summarizer returned nonblank text
    if not isinstance(summary_text, str) or not summary_text.strip():
        raise InvalidSummaryError("Summarizer must return nonblank text")

    # Create new SummaryRecord
    new_summary = SummaryRecord(content=summary_text)

    # Keep the exact recent message tail
    keep_recent_messages = state.messages[-keep_recent:]

    # Return new state with updated messages and summary, preserving preferences and tasks
    return MemoryState(
        messages=keep_recent_messages,
        summary=new_summary,
        preferences=dict(state.preferences),  # Safe copy
        unresolved_tasks=tuple(state.unresolved_tasks),  # Safe copy
    )

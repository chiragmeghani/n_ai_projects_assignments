#!/usr/bin/env python
"""Test at-threshold behavior."""

from utils.models import MemoryState, MessageRecord, SummaryRecord
from main import select_messages_to_compact, compact_memory

# Test: Exactly at threshold (5 messages, threshold=5, keep_recent=2)
messages = tuple(MessageRecord(role="user", content=f"msg{i}") for i in range(1, 6))
state = MemoryState(
    messages=messages,
    summary=None,
    preferences={"key": "value"},
    unresolved_tasks=("task1",)
)

# Track if summarizer is called
summarizer_called = False
def mock_summarizer(summary_input):
    global summarizer_called
    summarizer_called = True
    return "Summary"

result = compact_memory(state, mock_summarizer, threshold=5, keep_recent=2)

print(f"Messages count: {len(state.messages)}")
print(f"Threshold: 5")
print(f"Condition (messages > threshold): {len(state.messages) > 5}")
print(f"Summarizer called: {summarizer_called}")
print(f"Result messages count: {len(result.messages)}")
print(f"Result summary: {result.summary}")
print(f"Result preferences: {result.preferences}")
print(f"Result tasks: {result.unresolved_tasks}")

if summarizer_called:
    print("\n❌ ERROR: Summarizer was called at threshold!")
else:
    print("\n✓ OK: Summarizer was not called at threshold")

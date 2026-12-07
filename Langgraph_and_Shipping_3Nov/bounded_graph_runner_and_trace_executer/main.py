"""Bounded Graph Runner and Trace Extractor.

Scenario
--------
A command-line research assistant needs a compact execution report for every
graph run. A supplied LangGraph may answer directly or call a local evidence
tool before producing its final answer.

Your task
---------
Complete only these three TODO functions:

1. build_run_input
2. extract_trace
3. run_graph

The result types, trace-normalization helpers, compiled research graph, Groq
client, evidence tool, and pytest fixtures are supplied. The application can
use GROQ_API_KEY during normal execution. Pytest injects a mocked LLM client,
so evaluation makes no real API call and requires no API key or network access.

Required behavior
-----------------
build_run_input:
- Reject blank or non-string user_text with ValueError.
- Reject recursion_limit values that are booleans, non-integers, or below 1.
- Strip surrounding whitespace from valid user text.
- Return GraphRunInput containing one HumanMessage and a config dictionary
  with the exact key "recursion_limit".

extract_trace:
- Accept LangGraph update events in their original order.
- Create one TraceStep for every node update, preserving event and node order.
- Use the supplied trace_step_from_update helper so node names, message types,
  tool names, tool-call IDs, and bounded output snippets are normalized.

run_graph:
- Build the graph input and config with build_run_input.
- Invalid input returns RunStatus.INVALID_INPUT without invoking the graph.
- Stream the supplied graph with stream_mode="updates".
- On success, return the final assistant answer, ordered trace, and a step_count
  equal to the number of TraceStep records.
- A completed run without a final assistant answer returns EMPTY_OUTPUT.
- GraphRecursionError returns LIMIT_REACHED instead of escaping.
- Any other graph exception returns GRAPH_ERROR without exposing raw exception
  text. Preserve trace events produced before either failure.

The evaluator checks only observable behavior. It does not require a particular
private implementation style.

Not required
------------
You do not need to build graph nodes, implement tools, write prompts, call a
real model during evaluation, configure LangSmith, build a CLI, or deploy an
application.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError

from utils.models import GraphRunInput, RunResult, RunStatus, TraceStep
from utils.trace_helpers import final_answer_from_events, trace_step_from_update


def build_run_input(user_text: str, recursion_limit: int) -> GraphRunInput:
    """Validate user input and build the graph input plus execution config."""
    # TODO 1: Reject blank or non-string text. Reject boolean, non-integer, or
    # below-one limits. Strip valid text and return GraphRunInput containing one
    # HumanMessage plus config={"recursion_limit": recursion_limit}.
    # Validate user_text: must be a string, non-empty, not just whitespace
    if not isinstance(user_text, str) or isinstance(user_text, bool):
        raise ValueError("user_text must be a non-empty string")

    stripped_text = user_text.strip()
    if not stripped_text:
        raise ValueError("user_text must not be empty or whitespace-only")

    # Validate recursion_limit: must be an integer (not boolean), and >= 1
    if isinstance(recursion_limit, bool) or not isinstance(recursion_limit, int):
        raise ValueError("recursion_limit must be a positive integer")

    if recursion_limit < 1:
        raise ValueError("recursion_limit must be at least 1")

    return GraphRunInput(
        graph_input={"messages": [HumanMessage(content=stripped_text)]},
        config={"recursion_limit": recursion_limit},
    )


def extract_trace(
    events: Iterable[Mapping[str, Any]],
) -> list[TraceStep]:
    """Convert ordered LangGraph update events into normalized trace steps."""
    # TODO 2: Visit events and their node updates in original order. Produce
    # one TraceStep for each node update by calling trace_step_from_update.
    trace_steps: list[TraceStep] = []

    for event in events:
        # Each event is a mapping where keys are node names and values are updates
        for node_name, update in event.items():
            step = trace_step_from_update(node_name, update)
            trace_steps.append(step)

    return trace_steps


def run_graph(graph: Any, user_text: str, recursion_limit: int) -> RunResult:
    """Run a graph safely and return its final answer plus bounded trace."""
    # TODO 3: Validate through build_run_input, stream with
    # stream_mode="updates", and preserve all emitted events. Return the
    # documented SUCCESS, EMPTY_OUTPUT, INVALID_INPUT, LIMIT_REACHED, or
    # GRAPH_ERROR result without leaking raw exception text.

    # Step 1: Validate input
    try:
        graph_input = build_run_input(user_text, recursion_limit)
    except ValueError:
        return RunResult.fromtrace(
            status=RunStatus.INVALID_INPUT,
            final_answer=None,
            trace=(),
        )

    # Step 2: Stream the graph and collect events
    events: list[Mapping[str, Any]] = []
    try:
        for event in graph.stream(
            graph_input.graph_input,
            config=graph_input.config,
            stream_mode="updates",
        ):
            events.append(event)
    except GraphRecursionError:
        # Convert recursion error to LIMIT_REACHED status, preserving events
        trace = tuple(extract_trace(events))
        final_answer = final_answer_from_events(events)
        return RunResult.fromtrace(
            status=RunStatus.LIMIT_REACHED,
            final_answer=final_answer,
            trace=trace,
        )
    except Exception:
        # Convert any other exception to GRAPH_ERROR, preserving events
        trace = tuple(extract_trace(events))
        final_answer = final_answer_from_events(events)
        return RunResult.fromtrace(
            status=RunStatus.GRAPH_ERROR,
            final_answer=final_answer,
            trace=trace,
        )

    # Step 3: Extract trace and final answer
    trace = tuple(extract_trace(events))
    final_answer = final_answer_from_events(events)

    # Step 4: Determine status based on whether we have a final answer
    if final_answer is None:
        return RunResult.fromtrace(
            status=RunStatus.EMPTY_OUTPUT,
            final_answer=None,
            trace=trace,
        )

    return RunResult.fromtrace(
        status=RunStatus.COMPLETED,
        final_answer=final_answer,
        trace=trace,
    )

"""Retrieval as a Tool Loop.

A policy assistant may search a supplied local handbook when its model requests
evidence. Complete only search_handbook, execute_search_call, and
run_retrieval_loop.

The deterministic retriever, message/result types, tool schema, Groq-compatible
model client, and limits are supplied. Pytest injects a mocked model and local
retriever, so no API key or network access is required.

Required behavior:
- search_handbook passes the exact query to HANDBOOK_RETRIEVER, preserves result
  order and chunk IDs, and truncates each content field to CONTENT_LIMIT.
- execute_search_call accepts only a search_handbook call with a nonblank string
  query. It always preserves the call ID. Invalid calls return the documented
  error ToolResultMessage without searching.
- run_retrieval_loop validates max_steps as a positive non-boolean integer,
  starts with one UserMessage, calls model.complete(messages, tools), appends
  assistant messages and tool results in order, and supports later refined
  searches.
- A nonblank assistant response without tool calls terminates successfully.
- The evidence trace preserves search order, queries, and retrieved chunk IDs.
- Reaching max_steps returns LIMIT_REACHED instead of looping forever.

Not required: building an index, web search, real model calls during evaluation,
prompt grading, answer-style grading, a UI, or deployment.
"""

from __future__ import annotations

from utils.handbook import CONTENT_LIMIT, HANDBOOK_RETRIEVER
from utils.models import (
    AssistantMessage,
    EvidenceChunk,
    EvidenceTrace,
    InvalidStepLimitError,
    RetrievalRunResult,
    RunStatus,
    SearchEvidence,
    ToolCall,
    ToolResultMessage,
    UserMessage,
    validate_max_steps,
)
from utils.tool_schema import SEARCH_TOOL_SCHEMA


def search_handbook(query: str) -> SearchEvidence:
    # TODO 1: Send the exact query to HANDBOOK_RETRIEVER. Preserve returned
    # order and chunk IDs, and truncate each content value to CONTENT_LIMIT.
    documents = HANDBOOK_RETRIEVER.invoke(query)
    chunks = tuple(
        EvidenceChunk(
            chunk_id=doc.chunk_id,
            content=doc.content[:CONTENT_LIMIT]
        )
        for doc in documents
    )
    return SearchEvidence(query=query, chunks=chunks)


def execute_search_call(tool_call: ToolCall) -> ToolResultMessage:
    # TODO 2: Accept only tool name "search_handbook" with a nonblank string
    # `query`. Always copy the request call ID into the ToolResultMessage.
    # Return the documented error result, without searching, for invalid calls.
    if tool_call.name != "search_handbook":
        return ToolResultMessage.invalid(tool_call)

    query = tool_call.arguments.get("query")
    if not isinstance(query, str) or not query.strip():
        return ToolResultMessage.invalid(tool_call)

    evidence = search_handbook(query)
    return ToolResultMessage.from_evidence(tool_call, evidence)


def run_retrieval_loop(model, user_message: str, max_steps: int) -> RetrievalRunResult:
    # TODO 3: Validate max_steps as a positive non-boolean integer. Maintain an
    # ordered UserMessage -> AssistantMessage -> ToolResultMessage loop, permit
    # refined searches, accumulate EvidenceTrace records, return success for a
    # nonblank final answer, and return LIMIT_REACHED at the hard step bound.
    validate_max_steps(max_steps)

    messages = [UserMessage(content=user_message)]
    evidence_traces = []
    model_steps = 0

    while model_steps < max_steps:
        model_steps += 1

        # Call model with current message history and tools
        assistant_response = model.complete(tuple(messages), (SEARCH_TOOL_SCHEMA,))
        messages.append(assistant_response)

        # If model returned a nonblank content without tool calls, we're done
        if assistant_response.content.strip() and not assistant_response.tool_calls:
            return RetrievalRunResult.completed(
                answer=assistant_response.content,
                evidence=tuple(evidence_traces),
                messages=tuple(messages),
                model_steps=model_steps
            )

        # Execute tool calls if present
        if assistant_response.tool_calls:
            for tool_call in assistant_response.tool_calls:
                tool_result = execute_search_call(tool_call)
                messages.append(tool_result)

                # Add successful searches to the evidence trace
                if tool_result.evidence:
                    chunk_ids = tuple(chunk.chunk_id for chunk in tool_result.evidence.chunks)
                    evidence_traces.append(
                        EvidenceTrace(
                            query=tool_result.evidence.query,
                            chunk_ids=chunk_ids
                        )
                    )

    # If we've exhausted max_steps without getting a final answer
    return RetrievalRunResult.limit_reached(
        evidence=tuple(evidence_traces),
        messages=tuple(messages),
        model_steps=model_steps
    )

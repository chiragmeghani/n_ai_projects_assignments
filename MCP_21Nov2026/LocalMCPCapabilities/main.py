"""Discover and Use Local MCP Capabilities.

A maintenance host connects to a supplied local MCP server over stdio. Complete
only build_server_params, discover_capabilities, and execute_request.

The server script, session context manager, request/result types, identifiers,
content helper, Groq-compatible host, and cleanup harness are supplied. Pytest
uses a local subprocess or fake session and makes no external network call.

Required behavior:
- build_server_params returns a FastMCP StdioTransport with command=sys.executable
  and args containing only the supplied server_path.
- discover_capabilities calls all three list methods, records resource URIs,
  tool names, and prompt names in returned order, and raises
  MissingCapabilityError if any required identifier is absent.
- execute_request supports only the declared Resource, Tool, and Prompt.
- Resource reads pass the declared URI. Tool calls pass the request arguments.
  Prompt retrieval passes the request arguments.
- Normalize returned text blocks into MCPResult.content without losing the
  requested primitive type or identifier.
- Unknown primitive values or identifiers return MCPResult with ok=False and
  error="unknown_capability" without calling the session.

Not required: writing a server, transport internals, process cleanup code,
OAuth, external apps, real model calls during evaluation, or deployment.
"""

from __future__ import annotations

import sys

from fastmcp.client.transports import StdioTransport

from utils.content import collect_text
from utils.models import (
    REQUIRED_PROMPT,
    REQUIRED_RESOURCE,
    REQUIRED_TOOL,
    CapabilitySet,
    MCPRequest,
    MCPResult,
    MissingCapabilityError,
    PrimitiveType,
)


def build_server_params(server_path: str) -> StdioTransport:
    return StdioTransport(command=sys.executable, args=[server_path])


async def discover_capabilities(session) -> CapabilitySet:
    capabilities = CapabilitySet(
        resources=tuple(str(resource.uri) for resource in await session.list_resources()),
        tools=tuple(str(tool.name) for tool in await session.list_tools()),
        prompts=tuple(str(prompt.name) for prompt in await session.list_prompts()),
    )

    missing = [
        identifier
        for identifier, discovered in (
            (REQUIRED_RESOURCE, capabilities.resources),
            (REQUIRED_TOOL, capabilities.tools),
            (REQUIRED_PROMPT, capabilities.prompts),
        )
        if identifier not in discovered
    ]
    if missing:
        raise MissingCapabilityError(f"Missing required capabilities: {', '.join(missing)}")

    return capabilities


async def execute_request(session, request: MCPRequest) -> MCPResult:
    try:
        primitive = PrimitiveType(request.primitive)
    except ValueError:
        primitive = request.primitive

    supported = {
        PrimitiveType.RESOURCE: REQUIRED_RESOURCE,
        PrimitiveType.TOOL: REQUIRED_TOOL,
        PrimitiveType.PROMPT: REQUIRED_PROMPT,
    }
    if not isinstance(primitive, PrimitiveType) or request.identifier != supported[primitive]:
        return MCPResult(
            ok=False,
            primitive=primitive,
            identifier=request.identifier,
            content=(),
            error="unknown_capability",
        )

    if primitive is PrimitiveType.RESOURCE:
        blocks = await session.read_resource(request.identifier)
    elif primitive is PrimitiveType.TOOL:
        response = await session.call_tool(request.identifier, request.arguments)
        blocks = response.content
    else:
        response = await session.get_prompt(request.identifier, request.arguments)
        # A prompt message usually wraps its text in a content block.
        blocks = [
            message if isinstance(message.content, str) else message.content
            for message in response.messages
        ]

    return MCPResult(
        ok=True,
        primitive=primitive,
        identifier=request.identifier,
        content=collect_text(blocks),
        error=None,
    )

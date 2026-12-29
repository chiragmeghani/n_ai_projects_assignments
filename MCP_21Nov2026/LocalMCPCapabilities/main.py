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
    # TODO 1: Return a FastMCP StdioTransport with command=sys.executable and args
    # containing only server_path. Do not add shell flags or another command.
    raise NotImplementedError(
        "TODO 1: build exact stdio server parameters for the supplied Python script"
    )


async def discover_capabilities(session) -> CapabilitySet:
    # TODO 2: Await list_resources, list_tools, and list_prompts. Preserve each
    # returned order in CapabilitySet and raise MissingCapabilityError when any
    # required resource URI, tool name, or prompt name is absent.
    raise NotImplementedError(
        "TODO 2: discover all MCP primitive types and verify required capabilities"
    )


async def execute_request(session, request: MCPRequest) -> MCPResult:
    # TODO 3: Dispatch only declared resource, tool, and prompt requests through
    # the matching session method and arguments. Normalize content with
    # collect_text while preserving primitive and identifier. Unknown requests
    # return ok=False/error="unknown_capability" without touching the session.
    raise NotImplementedError(
        "TODO 3: execute one declared MCP request and normalize its text result"
    )

Problem statement
You are building a maintenance host that connects to a supplied local MCP server over standard input and output. The host must configure the server process, discover required Resources, Tools, and Prompts, and dispatch one typed request safely.




Supplied Agent Flow:

Discover MCP capabilities
        -> model selects one MCP request
        -> execute Resource, Tool, or Prompt request
        -> return MCP result to model
        -> final model answer
The agent loop and Groq-compatible host are supplied. Evaluation replaces the model with a deterministic fake.



Your Task:

Complete only these three TODO functions in main.py:

build_server_params(server_path)
discover_capabilities(session)
execute_request(session, request)
The server script, session context manager, capability identifiers, request and result types, content helper, agent loop, and cleanup harness are supplied.



Required Capabilities:

Resource: equipment://catalog
Tool: check_availability
Prompt: maintenance_prompt


TODO 1: Configure the Local Server

Return a FastMCP StdioTransport with:

command=sys.executable
args=[server_path], containing only the supplied path
Do not hard-code another Python executable or add extra arguments.



TODO 2: Discover and Validate Capabilities

Call session.list_resources(), session.list_tools(), and session.list_prompts().
Build one CapabilitySet.
Store resource URIs as strings, tool names as strings, and prompt names as strings.
Preserve the server's returned order within each tuple.
Raise MissingCapabilityError if any required Resource, Tool, or Prompt is absent.


TODO 3: Execute a Typed Request

Accept PrimitiveType members and valid raw strings such as "resource", "tool", and "prompt".
Normalize valid raw strings to the matching PrimitiveType.
A Resource request must call session.read_resource(identifier).
A Tool request must call session.call_tool(identifier, arguments).
A Prompt request must call session.get_prompt(identifier, arguments).
Use the supplied collect_text() helper to normalize returned text into MCPResult.content.
Preserve the identifier and normalized primitive in a successful result.
Only the three required primitive and identifier combinations are supported. For an unknown primitive or mismatched identifier:

Return MCPResult.ok=False.
Set error="unknown_capability".
Return empty content.
Do not call any session execution method.


Recommended Implementation Order:

Implement build_server_params() with the exact executable and argument list.
Implement discover_capabilities() and verify all required identifiers.
Implement execute_request() one primitive at a time, then add the no-session-call path for unknown capabilities.
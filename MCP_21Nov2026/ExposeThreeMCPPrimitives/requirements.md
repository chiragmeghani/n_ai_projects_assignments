Problem statement
You are building a local equipment workshop server for MCP-compatible hosts. The Resource, Tool, and Prompt registrations are already supplied using the standalone FastMCP library. Your task is to complete the three function bodies so they return the required catalogue, availability result, and maintenance prompt.




Supplied Primitive Functions:

equipment_catalog(): Returns the complete immutable equipment catalogue as stable JSON.
check_availability(equipment_id: str): Returns the documented availability payload for known and unknown equipment IDs.
maintenance_prompt(equipment_id: str): Formats the supplied maintenance-request template.
Do not remove the supplied FastMCP decorators or change the function names, signatures, or type annotations.



Your Task:

Complete only these three TODO functions in main.py:

equipment_catalog()
check_availability(equipment_id: str)
maintenance_prompt(equipment_id: str)


TODO 1: Return the Resource Content

Complete equipment_catalog so the supplied Resource at equipment://catalog returns the complete catalogue JSON.

equipment://catalog
Resource discovery must identify equipment_catalog, and reading the URI must return the complete catalogue JSON.



TODO 2: Return the Tool Result

Complete check_availability so the supplied MCP Tool returns the documented payload.

The discovered tool name must be check_availability.
The generated input schema must require equipment_id.
The schema must describe equipment_id as a string.
Known and unknown equipment IDs must continue to return the supplied payload shapes.


TODO 3: Return the Prompt Content

Complete maintenance_prompt so the supplied MCP Prompt renders the maintenance-request template.

The discovered prompt name must be maintenance_prompt.
equipment_id must appear as a required prompt argument.
Rendering the prompt must insert the requested equipment ID into the supplied template.


Expected Discovery:

Resource: equipment_catalog at equipment://catalog
Tool: check_availability(equipment_id: str)
Prompt: maintenance_prompt(equipment_id: str)


Recommended Implementation Order:

Implement equipment_catalog() and verify its stable JSON output.
Implement check_availability() for both known and unknown equipment IDs.
Implement maintenance_prompt(), then confirm discovery schemas and repeated-call immutability.
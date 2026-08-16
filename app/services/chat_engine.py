"""
The core AI engine: takes a user's message, gives the LLM only the tools
their role is allowed to use, lets it decide whether to call a tool,
executes that tool through the secure execute_tool() checkpoint, and
returns a natural-language response.

This is the "intent detection + tool use" pattern -- instead of us
manually writing if/else intent classifiers, we let the LLM decide which
tool (if any) fits the user's request, but we still control WHICH tools
it's even allowed to see per role (RBAC) and independently re-verify
permission before executing (see tools.py).
"""
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage

from app.config import settings
from app.services.personas import get_persona_prompt
from app.services.tools import get_allowed_tools, execute_tool

# ----------------------------------------------------------------------
# Tool schemas the LLM sees (OpenAI-compatible function-calling format).
# Only tools relevant to at least one role are defined here; RBAC
# filtering happens in get_tool_schemas_for_role() below.
# ----------------------------------------------------------------------

ALL_TOOL_SCHEMAS = {
    "get_own_attendance": {
        "type": "function",
        "function": {
            "name": "get_own_attendance",
            "description": "Get the current user's own attendance percentage. Use when a student asks about their own attendance.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    "get_child_attendance": {
        "type": "function",
        "function": {
            "name": "get_child_attendance",
            "description": "Get the attendance percentage of the parent's linked child. Use when a parent asks about their child's attendance.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    "mark_attendance": {
        "type": "function",
        "function": {
            "name": "mark_attendance",
            "description": "Mark a specific student present or absent for today. Use when a teacher gives an instruction like 'mark Rahul absent'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "The student's ID, e.g. 'student1'"},
                    "status": {"type": "string", "enum": ["present", "absent"]},
                },
                "required": ["student_id", "status"],
            },
        },
    },
    "get_school_analytics": {
        "type": "function",
        "function": {
            "name": "get_school_analytics",
            "description": "Get school-wide attendance analytics. Use when the principal asks for overall/aggregate attendance data.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    "request_escalation": {
        "type": "function",
        "function": {
            "name": "request_escalation",
            "description": (
                "Request to connect the user with a real teacher or school management. "
                "This tool requires TWO calls to actually succeed: the first call will "
                "return a 'confirmation_required' status (not success) -- when you see "
                "that, ask the user to confirm before doing anything else. Only call "
                "this tool a second time after the user has explicitly said yes/confirmed. "
                "Never tell the user the request was submitted unless the tool result "
                "contains success: true."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string", "description": "Brief reason for the escalation"},
                },
                "required": [],
            },
        },
    },
}


def get_tool_schemas_for_role(role: str) -> list[dict]:
    allowed = get_allowed_tools(role)
    return [ALL_TOOL_SCHEMAS[name] for name in allowed if name in ALL_TOOL_SCHEMAS]


def chat(session: dict, user_message: str, language: str = "English") -> str:
    """
    Runs one full conversational turn: builds the message history, lets
    the LLM decide whether to call a tool, executes any tool calls
    through the secure RBAC checkpoint, and returns the final reply.
    """
    role = session["role"]
    name = session["name"]

    system_prompt = get_persona_prompt(role, name, language)
    tool_schemas = get_tool_schemas_for_role(role)

    llm = ChatGroq(
        model=settings.LLM_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=0.3,
    )
    llm_with_tools = llm.bind_tools(tool_schemas) if tool_schemas else llm

    # Rebuild LangChain message objects from stored history
    messages = [SystemMessage(content=system_prompt)]
    for turn in session["chat_history"]:
        if turn["role"] == "user":
            messages.append(HumanMessage(content=turn["content"]))
        else:
            messages.append(AIMessage(content=turn["content"]))
    messages.append(HumanMessage(content=user_message))

    # First LLM call -- it may respond directly, or request a tool call
    response = llm_with_tools.invoke(messages)

    if response.tool_calls:
        messages.append(response)
        for tool_call in response.tool_calls:
            result = execute_tool(session, tool_call["name"], tool_call["args"])
            messages.append(ToolMessage(content=str(result), tool_call_id=tool_call["id"]))

        # Second call -- let the LLM turn the tool result into a natural reply
        final_response = llm_with_tools.invoke(messages)
        reply_text = final_response.content
    else:
        reply_text = response.content

    # Save this turn to session memory
    session["chat_history"].append({"role": "user", "content": user_message})
    session["chat_history"].append({"role": "assistant", "content": reply_text})

    return reply_text
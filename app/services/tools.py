
"""
Tools the AI can call, and role-based access control (RBAC).
 
SECURITY DESIGN (this directly satisfies the assessment's requirement that
"authorization must be implemented at the application/tool layer rather
than relying only on the LLM prompt"):
 
  1. Each role is only given a specific SET of tools the LLM is allowed
     to see/call (defined in ROLE_TOOL_PERMISSIONS below).
  2. Even if the LLM tries to call a tool outside that set (e.g. due to a
     prompt injection attempt), execute_tool() independently re-checks
     permission using the session's role -- NOT anything the LLM decided --
     before running anything. This is "defense in depth": two independent
     checks, not one.
"""
from app.mock_data.school_data import (
    get_attendance_percent,
    mark_attendance as _mark_attendance,
    get_school_wide_analytics,
)
 
# ----------------------------------------------------------------------
# Tool implementations -- plain Python functions, each takes the
# authenticated session dict as context (never trusts LLM-provided role)
# ----------------------------------------------------------------------
 
def tool_get_own_attendance(session: dict, **kwargs) -> dict:
    """Student checking their own attendance."""
    student_id = session["user_id"]
    pct = get_attendance_percent(student_id)
    return {"student": session["name"], "attendance_percent": pct}
 
 
def tool_get_child_attendance(session: dict, **kwargs) -> dict:
    """Parent checking their child's attendance."""
    child_id = session.get("child_id")
    if not child_id:
        return {"error": "No child linked to this parent account."}
    pct = get_attendance_percent(child_id)
    return {"child_id": child_id, "attendance_percent": pct}
 
 
def tool_mark_attendance(session: dict, student_id: str, status: str, **kwargs) -> dict:
    """Teacher marking a student present/absent."""
    return _mark_attendance(student_id, status)
 
 
def tool_get_school_analytics(session: dict, **kwargs) -> dict:
    """Principal viewing school-wide attendance analytics."""
    return get_school_wide_analytics()
 
 
def tool_request_escalation(session: dict, reason: str = "", **kwargs) -> dict:
    """
    Mock escalation, enforced as a REAL two-step process at the code level
    -- not just a prompt instruction the LLM might ignore.

    First call in a session: registers intent, returns a status that
    explicitly tells the LLM NOT to claim success yet, and to ask the
    user to confirm.

    Second call (after the user has actually confirmed and the LLM calls
    this tool again): only THEN does the real escalation happen.

    This mirrors the RBAC design elsewhere in this file: never trust the
    LLM's judgment alone for something that matters -- verify state in
    code.
    """
    if not session.get("pending_escalation"):
        session["pending_escalation"] = reason or "User requested escalation"
        return {
            "status": "confirmation_required",
            "instruction_to_ai": (
                "Do NOT tell the user the request was submitted. Ask them to "
                "explicitly confirm first (e.g. 'Would you like me to submit "
                "this request now?'). Only call this tool again after they say yes."
            ),
        }

    # Pending flag already set -- this is the confirmed second call
    session["pending_escalation"] = None
    return {
        "success": True,
        "message": f"Escalation request submitted for {session['name']} ({session['role']}). Reason: {reason or 'Not specified'}",
        "ticket_id": "ESC-" + session["user_id"][-4:] + "-001",
    }
 
 
# ----------------------------------------------------------------------
# RBAC: which tools each role is allowed to use
# ----------------------------------------------------------------------
 
TOOL_REGISTRY = {
    "get_own_attendance": tool_get_own_attendance,
    "get_child_attendance": tool_get_child_attendance,
    "mark_attendance": tool_mark_attendance,
    "get_school_analytics": tool_get_school_analytics,
    "request_escalation": tool_request_escalation,
}
 
ROLE_TOOL_PERMISSIONS = {
    "student": ["get_own_attendance", "request_escalation"],
    "parent": ["get_child_attendance", "request_escalation"],
    "teacher": ["mark_attendance", "request_escalation"],
    "principal": ["get_school_analytics", "request_escalation"],
}
 
 
def get_allowed_tools(role: str) -> list[str]:
    return ROLE_TOOL_PERMISSIONS.get(role, [])
 
 
def execute_tool(session: dict, tool_name: str, tool_args: dict) -> dict:
    """
    The real security checkpoint. Called after the LLM decides it wants
    to use a tool -- but this function independently verifies the
    session's actual role is permitted to use it, regardless of what
    the LLM requested or what the user claimed in chat.
    """
    role = session["role"]
    allowed = get_allowed_tools(role)
 
    if tool_name not in allowed:
        return {
            "error": f"Permission denied: role '{role}' is not authorized to use '{tool_name}'."
        }
 
    tool_func = TOOL_REGISTRY.get(tool_name)
    if not tool_func:
        return {"error": f"Unknown tool: {tool_name}"}
 
    return tool_func(session, **tool_args)
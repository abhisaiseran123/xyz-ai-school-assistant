"""
Mock authentication: a simplified stand-in for real login (e.g. the
student-portal/parent-portal systems mentioned in the assessment would
handle real auth; XYZ AI would receive an already-authenticated session).

CRITICAL SECURITY PRINCIPLE: once a session is created here, the role
stored in it is the ONLY source of truth for permissions from this point
on. The chat engine and tools NEVER trust a role claimed inside a chat
message -- only what's stored in this session store.
"""
import uuid
from app.mock_data.school_data import USERS

# In-memory session store: {session_id: user_info_dict}
# NOTE: resets on server restart -- fine for this assessment's scope.
SESSIONS: dict[str, dict] = {}


def login(user_id: str) -> dict:
    """
    Mock login -- in a real system this would verify a password/OTP.
    Here we just look up the mock user directory.
    """
    user = USERS.get(user_id)
    if not user:
        raise ValueError(f"Unknown user_id: {user_id}")

    session_id = str(uuid.uuid4())
    SESSIONS[session_id] = user.copy()
    SESSIONS[session_id]["chat_history"] = []
    return {"session_id": session_id, "user": user}


def get_session(session_id: str) -> dict:
    session = SESSIONS.get(session_id)
    if not session:
        raise ValueError("Invalid or expired session. Please log in again.")
    return session

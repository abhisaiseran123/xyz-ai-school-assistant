from pydantic import BaseModel
from typing import Optional


class LoginRequest(BaseModel):
    user_id: str  # e.g. "student1", "parent1", "teacher1", "principal1"


class LoginResponse(BaseModel):
    session_id: str
    name: str
    role: str


class ChatRequest(BaseModel):
    session_id: str
    message: str
    language: Optional[str] = "English"


class ChatResponse(BaseModel):
    reply: str

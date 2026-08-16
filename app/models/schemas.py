from pydantic import BaseModel
from typing import Optional


class LoginRequest(BaseModel):
    user_id: str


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
    awaiting_confirmation: bool = False
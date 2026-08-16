from fastapi import APIRouter, HTTPException
from app.models.schemas import ChatRequest, ChatResponse
from app.services.auth import get_session
from app.services.chat_engine import chat

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        session = get_session(request.session_id)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

    try:
        reply, awaiting_confirmation = chat(session, request.message, request.language or "English")
        return ChatResponse(reply=reply, awaiting_confirmation=awaiting_confirmation)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat failed: {e}")
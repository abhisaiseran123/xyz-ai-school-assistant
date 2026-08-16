from fastapi import APIRouter, HTTPException
from app.models.schemas import LoginRequest, LoginResponse
from app.services.auth import login

router = APIRouter()


@router.post("/login", response_model=LoginResponse)
async def login_endpoint(request: LoginRequest):
    try:
        result = login(request.user_id)
        return LoginResponse(
            session_id=result["session_id"],
            name=result["user"]["name"],
            role=result["user"]["role"],
        )
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

from fastapi import FastAPI
from app.routers import auth, chat, transcribe

app = FastAPI(
    title="XYZ AI - Human-Like School Assistant",
    description="Multi-role AI assistant for Students, Parents, Teachers, and Principals",
    version="1.0.0",
)

app.include_router(auth.router, tags=["Auth"])
app.include_router(chat.router, tags=["Chat"])
app.include_router(transcribe.router, tags=["Voice"])


@app.get("/health")
async def health_check():
    return {"status": "ok"}
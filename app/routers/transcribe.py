from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.voice import transcribe_audio

router = APIRouter()


@router.post("/transcribe")
async def transcribe_endpoint(file: UploadFile = File(...)):
    try:
        audio_bytes = await file.read()
        text = transcribe_audio(audio_bytes, file.filename or "audio.wav")
        return {"text": text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {e}")
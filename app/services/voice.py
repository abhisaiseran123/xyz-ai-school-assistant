"""
Speech-to-text via Groq's hosted Whisper model. Reuses the same
GROQ_API_KEY already used for the chat LLM -- no separate voice API
needed.
"""
from groq import Groq
from app.config import settings


def transcribe_audio(audio_bytes: bytes, filename: str = "audio.wav") -> str:
    client = Groq(api_key=settings.GROQ_API_KEY)
    transcription = client.audio.transcriptions.create(
        file=(filename, audio_bytes),
        model="whisper-large-v3",
    )
    return transcription.text
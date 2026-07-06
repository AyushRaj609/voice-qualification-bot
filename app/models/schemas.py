from pydantic import BaseModel
from typing import Optional, Dict

class SessionStartRequest(BaseModel):
    workflow: str

class SessionStartResponse(BaseModel):
    session_id: str
    current_state: str
    bot_response: str
    audio_payload: Optional[str] = None

class SessionResponse(BaseModel):
    session_id: str
    workflow: str
    current_state: str
    transcript: Optional[str] = None
    bot_response: str
    audio_payload: Optional[str] = None
    invalid_attempts: int = 0
    result: Optional[str] = None
    conversation_duration: float = 0.0
    chat_history: Optional[list] = None

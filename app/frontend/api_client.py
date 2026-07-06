import logging
import requests
from typing import Optional, Dict, Any

logger = logging.getLogger("voice_bot_frontend")
BACKEND_URL = "http://localhost:8000"

class APIClient:
    """REST Client for calling the FastAPI state machine backend."""

    @classmethod
    def start_session(cls, workflow: str) -> Optional[Dict[str, Any]]:
        url = f"{BACKEND_URL}/session/start"
        try:
            res = requests.post(url, json={"workflow": workflow}, timeout=30)
            if res.status_code == 201:
                return res.json()
            logger.error(f"Failed to start session: {res.status_code} - {res.text}")
        except Exception as e:
            logger.error(f"API Error in start_session: {e}")
        return None

    @classmethod
    def submit_text_answer(cls, session_id: str, text_answer: str) -> Optional[Dict[str, Any]]:
        url = f"{BACKEND_URL}/session/answer"
        try:
            data = {"session_id": session_id, "text_answer": text_answer}
            res = requests.post(url, data=data, timeout=30)
            if res.status_code == 200:
                return res.json()
            logger.error(f"Failed to submit text: {res.status_code} - {res.text}")
        except Exception as e:
            logger.error(f"API Error in submit_text_answer: {e}")
        return None

    @classmethod
    def submit_audio_answer(cls, session_id: str, audio_bytes: bytes) -> Optional[Dict[str, Any]]:
        url = f"{BACKEND_URL}/session/answer"
        try:
            data = {"session_id": session_id}
            files = {"audio_file": ("recording.wav", audio_bytes, "audio/wav")}
            res = requests.post(url, data=data, files=files, timeout=30)
            if res.status_code == 200:
                return res.json()
            logger.error(f"Failed to submit audio: {res.status_code} - {res.text}")
        except Exception as e:
            logger.error(f"API Error in submit_audio_answer: {e}")
        return None

    @classmethod
    def end_session(cls, session_id: str) -> Optional[Dict[str, Any]]:
        url = f"{BACKEND_URL}/session/end"
        try:
            res = requests.post(url, data={"session_id": session_id}, timeout=30)
            if res.status_code == 200:
                return res.json()
            logger.error(f"Failed to end session: {res.status_code} - {res.text}")
        except Exception as e:
            logger.error(f"API Error in end_session: {e}")
        return None

    @classmethod
    def get_session_status(cls, session_id: str) -> Optional[Dict[str, Any]]:
        url = f"{BACKEND_URL}/session/{session_id}"
        try:
            res = requests.get(url, timeout=30)
            if res.status_code == 200:
                return res.json()
            logger.error(f"Failed to get status: {res.status_code} - {res.text}")
        except Exception as e:
            logger.error(f"API Error in get_session_status: {e}")
        return None

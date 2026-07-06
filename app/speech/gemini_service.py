import logging
import os
from typing import Optional, List
from google import genai
from app.core.config_manager import ConfigurationManager

logger = logging.getLogger("voice_bot")


class GeminiService:
    """Wrapper service for Google Gemini SDK GenAI client with key rotation."""

    _keys: List[str] = []
    _current_index = 0
    _client = None

    @classmethod
    def _load_keys(cls):
        if cls._keys:
            return

        primary_key = ConfigurationManager.get_gemini_api_key()
        if primary_key:
            cls._keys.append(primary_key)

        for i in range(2, 10):
            key = os.getenv(f"GEMINI_API_KEY_{i}")
            if key:
                cls._keys.append(key)

        if not cls._keys:
            raise RuntimeError("No Gemini API keys configured.")

    @classmethod
    def get_client(cls, force_rotate: bool = False) -> Optional[genai.Client]:
        cls._load_keys()

        if force_rotate:
            cls._current_index = (cls._current_index + 1) % len(cls._keys)
            cls._client = None
            logger.info(f"Rotating to Gemini API key #{cls._current_index}")

        if cls._client is None:
            active_key = cls._keys[cls._current_index]
            try:
                cls._client = genai.Client(api_key=active_key)
            except Exception:
                if not force_rotate:
                    return cls.get_client(force_rotate=True)
                return None

        return cls._client
import os
from pathlib import Path
from dotenv import load_dotenv

# Load env file from the project root
BASE_DIR = Path(__file__).resolve().parent.parent.parent
env_path = BASE_DIR / ".env"
load_dotenv(dotenv_path=env_path)

class ConfigurationManager:
    """Manages application configurations and environment variables."""

    @classmethod
    def get_openai_api_key(cls) -> str:
        return os.getenv("OPENAI_API_KEY", "")

    @classmethod
    def get_gemini_api_key(cls) -> str:
        return os.getenv("GEMINI_API_KEY", "")

    @classmethod
    def get_openai_model(cls) -> str:
        return os.getenv("OPENAI_MODEL", "gpt-4.1-nano")

    @classmethod
    def get_gemini_stt_model(cls) -> str:
        return os.getenv("GEMINI_STT_MODEL", "gemini-2.0-flash")

    @classmethod
    def get_gemini_tts_model(cls) -> str:
        return os.getenv("GEMINI_TTS_MODEL", "gemini-2.0-flash")

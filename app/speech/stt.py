import io
import logging
import tempfile
import os
from google.genai import types
from app.speech.gemini_service import GeminiService
from app.core.config_manager import ConfigurationManager

logger = logging.getLogger("voice_bot")

class SpeechToTextService:
    """Transcribes voice recordings using Gemini (or Whisper as a fallback)."""

    @classmethod
    def transcribe(cls, audio_bytes: bytes) -> str:
        """Converts audio bytes to text, trying rotated keys if we hit limits."""
        if not audio_bytes or len(audio_bytes) < 100:
            logger.warning("Empty or too small audio payload. Skipping STT.")
            return ""

        mime_type = cls._detect_mime_type(audio_bytes)
        model = ConfigurationManager.get_gemini_stt_model()
        
        # Try each available API key in case of rate limits
        max_attempts = 4
        for attempt in range(max_attempts):
            client = GeminiService.get_client(force_rotate=(attempt > 0))
            if not client:
                logger.warning("STT: No Gemini client available.")
                break
                
            try:
                part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type)
                response = client.models.generate_content(
                    model=model,
                    contents=[
                        part,
                        "Please transcribe this spoken audio exactly. Return only the transcription text. Do not add comments or annotations."
                    ]
                )
                transcript = response.text.strip() if response.text else ""
                if transcript:
                    logger.info(f"STT Transcript (Gemini key index {attempt}): '{transcript}'")
                    return transcript
            except Exception as e:
                logger.warning(f"Gemini Speech-to-Text attempt {attempt+1} failed with error: {e}")

        # Use Whisper if all Gemini keys are exhausted
        logger.info("STT: All Gemini keys failed. Trying OpenAI Whisper fallback...")
        transcript = cls._openai_whisper_transcribe(audio_bytes)
        if transcript:
            return transcript

        logger.warning("STT: All transcription engines failed. Returning empty.")
        return ""

    @classmethod
    def _openai_whisper_transcribe(cls, audio_bytes: bytes) -> str:
        """Whisper transcription fallback."""
        try:
            from openai import OpenAI
            key = ConfigurationManager.get_openai_api_key()
            if not key or "sk-" not in key:
                logger.warning("STT: OpenAI key not available for Whisper fallback.")
                return ""

            client = OpenAI(api_key=key)
            mime_type = cls._detect_mime_type(audio_bytes)

            ext = ".webm"
            if "wav" in mime_type:
                ext = ".wav"
            elif "mp3" in mime_type:
                ext = ".mp3"
            elif "ogg" in mime_type:
                ext = ".ogg"

            tmp_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
                    tmp.write(audio_bytes)
                    tmp_path = tmp.name

                with open(tmp_path, "rb") as audio_file:
                    response = client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file,
                        language="en"
                    )
                transcript = response.text.strip() if response.text else ""
                if transcript:
                    logger.info(f"STT (Whisper): '{transcript}'")
                return transcript
            finally:
                if tmp_path and os.path.exists(tmp_path):
                    os.unlink(tmp_path)

        except Exception as e:
            logger.error(f"OpenAI Whisper STT failed: {e}")
            return ""

    @classmethod
    def _detect_mime_type(cls, audio_bytes: bytes) -> str:
        """Checks header bytes to guess the audio format."""
        if audio_bytes[:4] == b"RIFF":
            return "audio/wav"
        if audio_bytes[:4] == b"OggS":
            return "audio/ogg"
        if audio_bytes[:4] == b"\x1a\x45\xdf\xa3":
            return "audio/webm"
        if audio_bytes[:3] == b"ID3" or (audio_bytes[0:2] == b"\xff\xfb"):
            return "audio/mp3"
        return "audio/webm"

import io
import wave
import logging
import base64
from typing import Optional
from google.genai import types
from app.speech.gemini_service import GeminiService
from app.core.config_manager import ConfigurationManager

logger = logging.getLogger("voice_bot")

class TextToSpeechService:
    """Service to convert bot response text into spoken audio using Google Gemini TTS API with key rotation."""

    @classmethod
    def synthesize(cls, text: str) -> Optional[str]:
        """Synthesizes text into spoken audio, returning a base64 Data URL string."""
        
        # --- Layer 1: Google Gemini TTS with Key Rotation ---
        model = ConfigurationManager.get_gemini_tts_model()
        max_attempts = 4
        
        for attempt in range(max_attempts):
            client = GeminiService.get_client(force_rotate=(attempt > 0))
            if not client:
                logger.warning("TTS: No Gemini client available.")
                break
                
            try:
                logger.info(f"TTS: Attempting Gemini TTS synthesis with model: {model} (attempt {attempt+1})")
                config = types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name="Kore"
                            )
                        )
                    )
                )
                response = client.models.generate_content(
                    model=model,
                    contents=text,
                    config=config
                )

                audio_bytes = None
                mime_type = None

                if response.candidates and response.candidates[0].content.parts:
                    for part in response.candidates[0].content.parts:
                        if part.inline_data:
                            audio_bytes = part.inline_data.data
                            mime_type = part.inline_data.mime_type
                            break

                if audio_bytes:
                    if mime_type and ("pcm" in mime_type.lower() or mime_type == "audio/raw"):
                        logger.info("TTS: Wrapping raw PCM into WAV format.")
                        audio_bytes = cls._pcm_to_wav(audio_bytes)
                    
                    b64_data = base64.b64encode(audio_bytes).decode("utf-8")
                    logger.info(f"TTS: Synthesized successfully with Gemini key index {attempt}")
                    return f"data:audio/wav;base64,{b64_data}"
                
            except Exception as e:
                logger.warning(f"Gemini TTS attempt {attempt+1} failed with error: {e}")
                # Rotate and try next key

        # --- Layer 2: OpenAI TTS Fallback ---
        try:
            from app.llm.openai_service import OpenAIService
            openai_client = OpenAIService._get_client()
            if openai_client:
                logger.info("TTS: Attempting OpenAI tts-1 fallback...")
                response = openai_client.audio.speech.create(
                    model="tts-1",
                    voice="alloy",
                    input=text,
                    response_format="wav"
                )
                audio_bytes = response.read()
                if audio_bytes:
                    logger.info("TTS: Successfully synthesized speech using OpenAI tts-1.")
                    b64_data = base64.b64encode(audio_bytes).decode("utf-8")
                    return f"data:audio/wav;base64,{b64_data}"
        except Exception as e:
            logger.error(f"OpenAI TTS fallback failed: {e}. Trying public translator fallback...")

        # --- Layer 3: Google Translate Public TTS Fallback ---
        try:
            logger.info("TTS: Attempting public Google Translate TTS fallback...")
            import urllib.parse
            import requests
            encoded_text = urllib.parse.quote(text)
            url = f"https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&q={encoded_text}&tl=en"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            r = requests.get(url, headers=headers, timeout=5)
            if r.status_code == 200 and r.content:
                logger.info("TTS: Successfully synthesized speech using Google Translate.")
                b64_data = base64.b64encode(r.content).decode("utf-8")
                return f"data:audio/mpeg;base64,{b64_data}"
        except Exception as e:
            logger.error(f"Google Translate TTS fallback failed: {e}")

        logger.error("TTS: All speech synthesis layers failed. Returning None.")
        return None

    @classmethod
    def _pcm_to_wav(cls, pcm_data: bytes, sample_rate: int = 24000) -> bytes:
        """Converts raw 16-bit mono PCM audio data into a playable WAV container."""
        wav_buf = io.BytesIO()
        with wave.open(wav_buf, "wb") as wav_file:
            wav_file.setnchannels(1)      # Mono
            wav_file.setsampwidth(2)      # 16-bit (2 bytes)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(pcm_data)
        return wav_buf.getvalue()

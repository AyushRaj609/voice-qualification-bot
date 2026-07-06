import re
import logging
from app.llm.openai_service import OpenAIService

logger = logging.getLogger("voice_bot")

class AnswerNormalizer:
    """Normalizes spoken or typed user transcripts into YES, NO, or UNKNOWN."""

    @classmethod
    def normalize(cls, question: str, user_reply: str, chat_history: list = None) -> str:
        """Determines intent (YES/NO/UNKNOWN) using OpenAI LLM, with history context."""
        logger.info(f"Normalizer: Sending reply '{user_reply}' to OpenAI...")
        llm_val = OpenAIService.normalize_answer(question, user_reply, chat_history)
        logger.info(f"Normalizer (LLM): OpenAI mapped reply to {llm_val}")
        return llm_val

    @classmethod
    def _clean_text(cls, text: str) -> str:
        text = text.lower().strip()
        # Remove punctuation
        text = re.sub(r"[^\w\s\-\']", "", text)
        return text

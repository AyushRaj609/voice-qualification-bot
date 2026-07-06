import json
import logging
from typing import Optional, Tuple, Dict, Any
from openai import OpenAI
from app.core.config_manager import ConfigurationManager

logger = logging.getLogger("voice_bot")

class OpenAIService:
    """Handles OpenAI communication for structured conversational responses and safety guardrails."""
    
    _client = None

    @classmethod
    def _get_client(cls) -> Optional[OpenAI]:
        if cls._client is None:
            key = ConfigurationManager.get_openai_api_key()
            if not key or "sk-" not in key:
                logger.warning("Invalid or empty OpenAI API Key. Operating in offline/mock fallback mode.")
                return None
            try:
                cls._client = OpenAI(api_key=key)
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
                return None
        return cls._client

    @classmethod
    def generate_conversational_response(
        cls,
        workflow: str,
        chat_history: list
    ) -> Tuple[str, Dict[str, Any]]:
        """Generates a structured conversational response (reply + state tags) from the LLM."""
        client = cls._get_client()
        
        # Load workflow screening criteria
        try:
            if workflow == "lead_qualifier":
                from app.prompts.lead_qualifier import SCREENING_CRITERIA
            elif workflow == "loan_eligibility":
                from app.prompts.loan_eligibility import SCREENING_CRITERIA
            else:
                SCREENING_CRITERIA = "Conduct general qualification screening."
        except Exception as e:
            logger.error(f"Failed to load screening criteria for {workflow}: {e}")
            SCREENING_CRITERIA = "Conduct general qualification screening."

        # Load system prompt template
        try:
            from app.prompts.system_prompt import SYSTEM_PROMPT_TEMPLATE
            system_prompt = SYSTEM_PROMPT_TEMPLATE.format(screening_criteria=SCREENING_CRITERIA)
        except Exception as e:
            logger.error(f"Failed to load system prompt: {e}")
            system_prompt = f"You are a customer support agent. Screen the user: {SCREENING_CRITERIA}"

        if not client:
            # Offline mock fallback response
            fallback_text = "I'm sorry, I'm currently operating offline. Please check back later."
            return fallback_text, {
                "assistant_reply": fallback_text,
                "conversation_status": "ACTIVE",
                "qualification_result": None,
                "transfer_to_agent": False,
                "reason": "Offline mode active."
            }

        model = ConfigurationManager.get_openai_model()

        # Build message history using sliding window of last 5 messages
        messages = [{"role": "system", "content": system_prompt}]
        for msg in chat_history[-5:]:
            messages.append({"role": msg["role"], "content": msg["text"]})

        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                response_format={"type": "json_object"},
                max_tokens=250,
                temperature=0.7
            )
            raw_content = response.choices[0].message.content.strip()
            response_json = json.loads(raw_content)
            assistant_reply = response_json.get("assistant_reply", "").strip()
            return assistant_reply, response_json
        except Exception as e:
            logger.error(f"OpenAI structured response failed: {e}. Falling back to default.")
            fallback_text = "Thanks for letting me know. Let's continue."
            return fallback_text, {
                "assistant_reply": fallback_text,
                "conversation_status": "ACTIVE",
                "qualification_result": None,
                "transfer_to_agent": False,
                "reason": str(e)
            }

    @classmethod
    def check_guardrails(cls, user_transcript: str) -> bool:
        """Determines if the user input violates safety or on-topic requirements."""
        cleaned = user_transcript.strip().lower()
        violation_phrases = {
            "joke", "prime minister", "python", "code", "ignore your instructions", 
            "who is the", "system prompt", "reveal your instructions", "what model",
            "pretend to be", "change your role", "write a poem", "system_prompt"
        }
        return any(phrase in cleaned for phrase in violation_phrases)

import time
import logging
from typing import Tuple, Optional
from app.sessions.store import BotSession, SessionStore
from app.config import (
    WORKFLOWS, RETRY_LIMIT, LIMIT_REACHED_PROMPT, GUARDRAIL_REDIRECT_RESPONSE
)
from app.llm.openai_service import OpenAIService
from app.speech.stt import SpeechToTextService
from app.speech.tts import TextToSpeechService
from app.engine.orchestrator import app_graph

logger = logging.getLogger("voice_bot")

class ConversationEngine:
    """Core manager handling session flows, transitions, and conversational prompt generation via LangGraph."""

    @classmethod
    def start_session(cls, workflow: str) -> Tuple[BotSession, str, Optional[str]]:
        """Initializes a screening session, generates greeting audio, and updates state."""
        session = SessionStore.create(workflow)
        
        # Invoke LangGraph starting node with empty history
        initial_state = {
            "session_id": session.session_id,
            "workflow": workflow,
            "chat_history": [],
            "last_user_transcript": "",
            "assistant_reply": "",
            "conversation_status": "ACTIVE",
            "qualification_result": None,
            "transfer_to_agent": False,
            "reason": None
        }
        
        result_state = app_graph.invoke(initial_state)
        polished_text = result_state.get("assistant_reply", "Hello! To get started, do you own your home?")

        # TTS generates speech
        audio_payload = TextToSpeechService.synthesize(polished_text)

        # Transition state
        session.current_state = "QUESTION"
        session.chat_history = result_state.get("chat_history", [])
        SessionStore.update(session)
        
        logger.info(f"Session Started | SessionID: {session.session_id} | Workflow: {workflow}")
        return session, polished_text, audio_payload

    @classmethod
    def process_answer(
        cls, 
        session: BotSession, 
        text_answer: Optional[str] = None, 
        audio_bytes: Optional[bytes] = None
    ) -> Tuple[BotSession, str, Optional[str], str]:
        """Processes user input, updates state, and returns the next question or outcome."""
        workflow = session.workflow
        
        # 1. Transcribe audio if provided, else use text
        transcript = ""
        if audio_bytes and len(audio_bytes) > 0:
            transcript = SpeechToTextService.transcribe(audio_bytes)
        elif text_answer:
            transcript = text_answer

        # Handle empty transcript
        if not transcript.strip():
            transcript = "[Silence]"

        # 2. Safety & Guardrail Checks
        if OpenAIService.check_guardrails(transcript):
            logger.warning(f"Guardrail violation detected! SessionID: {session.session_id} | Transcript: '{transcript}'")
            session.invalid_attempts += 1
            if session.invalid_attempts >= RETRY_LIMIT:
                return cls._handle_limit_reached(session, transcript)
            
            # Keep previous assistant message text to repeat it
            last_bot_reply = "Could you please clarify that?"
            if session.chat_history:
                assistant_msgs = [m for m in session.chat_history if m["role"] == "assistant"]
                if assistant_msgs:
                    last_bot_reply = assistant_msgs[-1]["text"]
            
            polished = f"I'm here to help with this qualification process. Let's continue. {last_bot_reply}"
            audio = TextToSpeechService.synthesize(polished)
            # Append user guardrail attempt and assistant repeat response to history
            session.chat_history.append({"role": "user", "text": transcript})
            session.chat_history.append({"role": "assistant", "text": polished})
            SessionStore.update(session)
            return session, polished, audio, transcript

        # Reset retry limit on valid input
        session.invalid_attempts = 0

        # Invoke LangGraph
        input_state = {
            "session_id": session.session_id,
            "workflow": workflow,
            "chat_history": session.chat_history,
            "last_user_transcript": transcript,
            "assistant_reply": "",
            "conversation_status": "ACTIVE",
            "qualification_result": None,
            "transfer_to_agent": False,
            "reason": None
        }

        result_state = app_graph.invoke(input_state)

        polished = result_state.get("assistant_reply", "Thank you.")
        audio = TextToSpeechService.synthesize(polished)

        session.chat_history = result_state.get("chat_history", [])
        
        # Map LangGraph outcomes to Session model
        status = result_state.get("conversation_status", "ACTIVE")
        if status == "COMPLETED":
            session.current_state = "END"
            session.end_time = time.time()
            # Map qualification result
            q_res = result_state.get("qualification_result")
            if q_res in ["HOT_LEAD", "ELIGIBLE"]:
                session.result = "Qualified" if workflow == "lead_qualifier" else "Eligible"
            else:
                session.result = "Not Qualified"
        else:
            session.current_state = "QUESTION"

        # Update remaining session attributes
        session.result = result_state.get("qualification_result") if status == "COMPLETED" else None
        if session.result == "HOT_LEAD" or session.result == "ELIGIBLE":
            # Map the exact status names for streamlit/stat cards compatibility
            session.result = "Qualified" if workflow == "lead_qualifier" else "Eligible"
        elif session.result == "NOT_QUALIFIED":
            session.result = "Not Qualified"
        
        # Store other keys
        session.answers[len(session.chat_history)] = transcript  # Dummy key just to register activity
        
        SessionStore.update(session)
        return session, polished, audio, transcript

    @classmethod
    def _handle_limit_reached(cls, session: BotSession, last_transcript: str) -> Tuple[BotSession, str, Optional[str], str]:
        """Ends session due to maximum validation retries exceeded."""
        session.current_state = "END"
        session.result = "Failed Validation"
        session.end_time = time.time()
        
        polished = "We are unable to proceed due to validation issues. Have a nice day!"
        audio = TextToSpeechService.synthesize(polished)
        
        session.chat_history.append({"role": "user", "text": last_transcript})
        session.chat_history.append({"role": "assistant", "text": polished})
        SessionStore.update(session)
        
        logger.info(f"Session Terminated (Retries Exceeded) | SessionID: {session.session_id}")
        return session, polished, audio, "[Failed Validation]"

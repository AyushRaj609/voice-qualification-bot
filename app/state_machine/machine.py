import logging
import uuid
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple

from app.state_machine.states import ConversationState
from app.state_machine.normalizer import AnswerNormalizer
from app.state_machine.engine import DecisionEngine
from app.config import BOTS_CONFIG, MAX_FAILED_ATTEMPTS, INVALID_ANSWER_MESSAGE, TERMINATE_FAILED_MESSAGE

logger = logging.getLogger("voice_bot")

@dataclass
class BotSession:
    session_id: str
    bot_type: str
    current_state: ConversationState = ConversationState.IDLE
    answers: List[str] = field(default_factory=list)
    attempts: int = 0
    final_result: Optional[str] = None
    current_question: Optional[str] = None
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None

class ConversationManager:
    @staticmethod
    def start_session(bot_type: str) -> Tuple[BotSession, str]:
        config = BOTS_CONFIG.get(bot_type)
        if not config:
            raise ValueError(f"Unknown bot type: {bot_type}")

        session_id = str(uuid.uuid4())
        greeting = config["greeting"]
        first_question = config["questions"][0]

        # Combine greeting and first question for initial speech
        initial_speech = f"{greeting} {first_question}"

        session = BotSession(
            session_id=session_id,
            bot_type=bot_type,
            current_state=ConversationState.QUESTION_1,
            current_question=first_question,
            start_time=time.time()
        )

        logger.info(f"Session started | SessionID: {session_id} | BotType: {bot_type}")
        return session, initial_speech

    @staticmethod
    def process_answer(session: BotSession, raw_answer: str) -> Tuple[str, ConversationState]:
        if session.current_state == ConversationState.END:
            return "The conversation has already ended.", ConversationState.END

        config = BOTS_CONFIG.get(session.bot_type)
        if not config:
            raise ValueError(f"Unknown bot type: {session.bot_type}")

        normalized = AnswerNormalizer.normalize(raw_answer)
        logger.info(
            f"Processing answer | SessionID: {session.session_id} | "
            f"State: {session.current_state} | Raw: '{raw_answer}' | Normalized: {normalized}"
        )

        if normalized is not None:
            # Valid answer (YES/NO)
            session.answers.append(normalized)
            session.attempts = 0
            
            logger.info(
                f"Question completed | SessionID: {session.session_id} | "
                f"Question: '{session.current_question}' | Answer: {normalized}"
            )

            # Determine next state
            if session.current_state == ConversationState.QUESTION_1:
                session.current_state = ConversationState.QUESTION_2
                session.current_question = config["questions"][1]
                return session.current_question, session.current_state

            elif session.current_state == ConversationState.QUESTION_2:
                session.current_state = ConversationState.QUESTION_3
                session.current_question = config["questions"][2]
                return session.current_question, session.current_state

            elif session.current_state == ConversationState.QUESTION_3:
                session.current_state = ConversationState.RESULT
                
                # Evaluate results
                result_status, speech_text = DecisionEngine.evaluate(session.bot_type, session.answers)
                session.final_result = result_status
                session.current_state = ConversationState.END
                session.current_question = None
                session.end_time = time.time()

                logger.info(
                    f"Lead classified | SessionID: {session.session_id} | "
                    f"BotType: {session.bot_type} | Result: {result_status}"
                )
                logger.info(f"Conversation ended | SessionID: {session.session_id}")
                return speech_text, session.current_state

        else:
            # Invalid answer
            session.attempts += 1
            logger.warning(
                f"Invalid answer | SessionID: {session.session_id} | "
                f"Attempts: {session.attempts}/{MAX_FAILED_ATTEMPTS}"
            )

            if session.attempts >= MAX_FAILED_ATTEMPTS:
                session.final_result = "Failed Validation"
                session.current_state = ConversationState.END
                session.current_question = None
                session.end_time = time.time()
                
                logger.info(f"Lead classified | SessionID: {session.session_id} | Result: Failed Validation")
                logger.info(f"Conversation ended | SessionID: {session.session_id}")
                return TERMINATE_FAILED_MESSAGE, session.current_state
            
            # Repeat warning + the question
            repeat_speech = f"{INVALID_ANSWER_MESSAGE} {session.current_question}"
            return repeat_speech, session.current_state

        return "Internal state error.", ConversationState.END

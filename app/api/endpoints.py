import logging
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from app.models.schemas import SessionStartRequest, SessionStartResponse, SessionResponse
from app.sessions.store import SessionStore
from app.engine.conversation import ConversationEngine

logger = logging.getLogger("voice_bot")
router = APIRouter()

@router.post("/session/start", response_model=SessionStartResponse, status_code=status.HTTP_201_CREATED)
async def start_session(req: SessionStartRequest):
    if req.workflow not in ["lead_qualifier", "loan_eligibility"]:
        raise HTTPException(status_code=400, detail="Invalid workflow selected")
    try:
        session, polished_text, audio_payload = ConversationEngine.start_session(req.workflow)
        return SessionStartResponse(
            session_id=session.session_id,
            current_state=session.current_state,
            bot_response=polished_text,
            audio_payload=audio_payload
        )
    except Exception as e:
        logger.error(f"Error starting session: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/session/answer", response_model=SessionResponse)
async def answer_session(
    session_id: str = Form(...),
    text_answer: Optional[str] = Form(None),
    audio_file: Optional[UploadFile] = File(None)
):
    session = SessionStore.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    audio_bytes = None
    if audio_file:
        audio_bytes = await audio_file.read()

    try:
        updated_session, polished_text, audio_payload, transcript = ConversationEngine.process_answer(
            session, text_answer=text_answer, audio_bytes=audio_bytes
        )
        return SessionResponse(
            session_id=updated_session.session_id,
            workflow=updated_session.workflow,
            current_state=updated_session.current_state,
            transcript=transcript,
            bot_response=polished_text,
            audio_payload=audio_payload,
            invalid_attempts=updated_session.invalid_attempts,
            result=updated_session.result,
            conversation_duration=updated_session.conversation_duration,
            chat_history=updated_session.chat_history
        )
    except Exception as e:
        logger.error(f"Error processing answer for session {session_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/session/end", response_model=SessionResponse)
async def end_session(session_id: str = Form(...)):
    session = SessionStore.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    session.current_state = "END"
    import time
    if not session.end_time:
        session.end_time = time.time()
    SessionStore.update(session)

    return SessionResponse(
        session_id=session.session_id,
        workflow=session.workflow,
        current_state=session.current_state,
        transcript=None,
        bot_response="Conversation ended by user.",
        audio_payload=None,
        invalid_attempts=session.invalid_attempts,
        result=session.result,
        conversation_duration=session.conversation_duration,
        chat_history=session.chat_history
    )

@router.get("/session/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    session = SessionStore.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    from app.speech.tts import TextToSpeechService

    audio_payload = None
    bot_response = "Hello."
    
    if session.chat_history:
        assistant_msgs = [m for m in session.chat_history if m["role"] == "assistant"]
        if assistant_msgs:
            bot_response = assistant_msgs[-1]["text"]
            audio_payload = TextToSpeechService.synthesize(bot_response)

    return SessionResponse(
        session_id=session.session_id,
        workflow=session.workflow,
        current_state=session.current_state,
        transcript=None,
        bot_response=bot_response,
        audio_payload=audio_payload,
        invalid_attempts=session.invalid_attempts,
        result=session.result,
        conversation_duration=session.conversation_duration,
        chat_history=session.chat_history
    )

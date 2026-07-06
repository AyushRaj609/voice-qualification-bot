import time
import uuid
import threading
from typing import Dict, Optional
from dataclasses import dataclass, field

@dataclass
class BotSession:
    session_id: str
    workflow: str
    current_state: str  # IDLE, QUESTION, END
    invalid_attempts: int = 0
    answers: Dict[int, str] = field(default_factory=dict)
    result: Optional[str] = None
    chat_history: list = field(default_factory=list)
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None

    @property
    def conversation_duration(self) -> float:
        if self.end_time:
            return round(self.end_time - self.start_time, 2)
        return round(time.time() - self.start_time, 2)

class SessionStore:
    """Thread-safe in-memory session manager."""
    _lock = threading.Lock()
    _sessions: Dict[str, BotSession] = {}

    @classmethod
    def create(cls, workflow: str) -> BotSession:
        session_id = str(uuid.uuid4())
        session = BotSession(
            session_id=session_id,
            workflow=workflow,
            current_state="GREETING"
        )
        with cls._lock:
            cls._sessions[session_id] = session
        return session

    @classmethod
    def get(cls, session_id: str) -> Optional[BotSession]:
        with cls._lock:
            return cls._sessions.get(session_id)

    @classmethod
    def update(cls, session: BotSession) -> None:
        with cls._lock:
            cls._sessions[session.session_id] = session

    @classmethod
    def delete(cls, session_id: str) -> None:
        with cls._lock:
            cls._sessions.pop(session_id, None)

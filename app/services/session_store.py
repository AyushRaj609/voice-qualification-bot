import threading
from typing import Dict, Optional
from app.state_machine.machine import BotSession

class SessionStore:
    def __init__(self) -> None:
        self._sessions: Dict[str, BotSession] = {}
        self._lock = threading.Lock()

    def save(self, session: BotSession) -> None:
        with self._lock:
            self._sessions[session.session_id] = session

    def get(self, session_id: str) -> Optional[BotSession]:
        with self._lock:
            return self._sessions.get(session_id)

    def delete(self, session_id: str) -> Optional[BotSession]:
        with self._lock:
            return self._sessions.pop(session_id, None)

session_store = SessionStore()

from enum import Enum

class ConversationState(str, Enum):
    IDLE = "IDLE"
    GREETING = "GREETING"
    QUESTION_1 = "QUESTION_1"
    QUESTION_2 = "QUESTION_2"
    QUESTION_3 = "QUESTION_3"
    RESULT = "RESULT"
    END = "END"

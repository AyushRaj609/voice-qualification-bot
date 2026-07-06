import re
from typing import Optional

class AnswerNormalizer:
    YES_PHRASES = {
        "yes", "yeah", "yup", "correct", "absolutely", "sure", "of course",
        "yep", "indeed", "right", "okay", "ok"
    }
    
    NO_PHRASES = {
        "no", "nope", "nah", "not really", "don't think so", "dont think so",
        "never", "negative"
    }

    @classmethod
    def normalize(cls, text: str) -> Optional[str]:
        if not text:
            return None
            
        # Clean text: convert to lowercase, strip whitespace, remove punctuation
        cleaned = text.lower().strip()
        cleaned = re.sub(r"[^\w\s']", "", cleaned)
        cleaned = cleaned.strip()

        if cleaned in cls.YES_PHRASES:
            return "YES"
        if cleaned in cls.NO_PHRASES:
            return "NO"

        # Check if the text starts with yes/no or contains them clearly
        words = cleaned.split()
        if words:
            first_word = words[0]
            if first_word in cls.YES_PHRASES:
                return "YES"
            if first_word in cls.NO_PHRASES:
                return "NO"

        return None

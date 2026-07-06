from typing import List, Tuple
from app.config import BOTS_CONFIG

class DecisionEngine:
    @staticmethod
    def evaluate(bot_type: str, answers: List[str]) -> Tuple[str, str]:
        config = BOTS_CONFIG.get(bot_type)
        if not config:
            raise ValueError(f"Unknown bot type: {bot_type}")

        # Check if all answers are YES
        is_all_yes = all(ans == "YES" for ans in answers) if answers and len(answers) == 3 else False

        if is_all_yes:
            result_status = "Qualified" if bot_type == "lead_qualifier" else "Eligible"
            message = config["success_message"]
        else:
            result_status = "Not Qualified" if bot_type == "lead_qualifier" else "Not Eligible"
            message = config["failure_message"]

        return result_status, message

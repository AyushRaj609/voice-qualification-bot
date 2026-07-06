from typing import Dict

class DecisionEngine:
    """Evaluates qualification outcomes based on workflow history."""

    @classmethod
    def evaluate(cls, workflow: str, answers: Dict[int, str]) -> str:
        """Determines final result based on workflow type and answer map."""
        # Check if all questions are answered and are YES
        all_yes = all(answers.get(i) == "YES" for i in range(3))

        if workflow == "lead_qualifier":
            return "Qualified" if all_yes else "Not Qualified"
        elif workflow == "loan_eligibility":
            return "Eligible" if all_yes else "Not Eligible"
        
        return "Not Qualified"

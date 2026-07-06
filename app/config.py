from typing import Dict, Any

WORKFLOWS: Dict[str, Dict[str, Any]] = {
    "lead_qualifier": {
        "name": "Home Renovation Lead Qualifier",
        "greeting": "Hello! Thank you for calling. I just need to ask three quick questions so I can connect you with the right team.",
        "questions": [
            "Do you own your home?",
            "Is your renovation budget over $10,000?",
            "Are you planning to begin within the next three months?"
        ],
        "success_outcome": "Hot Lead",
        "success_response": "That's wonderful! Based on your answers, it looks like you're a great fit. I'll mark you as a priority lead, and one of our specialists will reach out shortly.",
        "failure_response": "Thank you for answering those questions. At the moment, we won't be moving forward, but we truly appreciate your time. Have a wonderful day."
    },
    "loan_eligibility": {
        "name": "Personal Loan Eligibility Screening",
        "greeting": "Hello! Welcome to QuickRupee. I'll quickly check whether you meet our initial eligibility criteria.",
        "questions": [
            "Are you currently a salaried employee?",
            "Is your monthly in-hand salary above ₹25,000?",
            "Do you currently live in a metro city like Delhi, Mumbai, or Bangalore?"
        ],
        "success_outcome": "Eligible",
        "success_response": "Excellent! Based on your answers, you meet our initial eligibility criteria. One of our loan advisors will contact you within the next 10 minutes.",
        "failure_response": "Thank you for your interest. Based on your responses, you don't currently meet our eligibility criteria. We appreciate your time and wish you all the best."
    }
}

RETRY_LIMIT = 3
INVALID_REPLY_PROMPT = "I'm sorry, I didn't catch that. Please answer with Yes or No."
LIMIT_REACHED_PROMPT = "I'm sorry, I am having trouble understanding you. I will end the call now. Have a nice day."
GUARDRAIL_REDIRECT_RESPONSE = "I'm here to help with this qualification process. Let's continue with the next question."

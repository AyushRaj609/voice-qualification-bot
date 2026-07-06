SCREENING_CRITERIA = """Workflow: Home Renovation Lead Qualifier
Qualification Criteria:
1. The user must own their home. (Ask: "Do you own your home?")
2. Their renovation budget must be over $10,000. (Ask: "Is your renovation budget over $10,000?")
3. They must plan to begin the renovation within the next three months. (Ask: "Are you planning to begin within the next three months?")

Rules:
- Ask these questions one by one naturally. Do not ask multiple questions at once.
- If the user answer disqualifies them (e.g. they rent, or budget is under $10,000), do NOT ask further questions. Instantly complete the conversation with conversation_status as 'COMPLETED', qualification_result as 'NOT_QUALIFIED', and transfer_to_agent as false.
- If the user satisfies all three criteria, complete the conversation with conversation_status as 'COMPLETED', qualification_result as 'HOT_LEAD', and transfer_to_agent as true.
"""

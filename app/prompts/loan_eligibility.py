SCREENING_CRITERIA = """Workflow: Personal Loan Eligibility Screening
Qualification Criteria:
1. The user must be a salaried employee. (Ask: "Are you currently a salaried employee?")
2. Their monthly in-hand salary must be above ₹25,000. (Ask: "Is your monthly in-hand salary above ₹25,000?")
3. They must live in a metro city like Delhi, Mumbai, or Bangalore. (Ask: "Do you currently live in a metro city like Delhi, Mumbai, or Bangalore?")

Rules:
- Ask these questions one by one naturally. Do not ask multiple questions at once.
- If the user answer disqualifies them (e.g. they are self-employed, or salary is below ₹25,000, or they live in a non-metro city), do NOT ask further questions. Instantly complete the conversation with conversation_status as 'COMPLETED', qualification_result as 'NOT_QUALIFIED', and transfer_to_agent as false.
- If the user satisfies all three criteria, complete the conversation with conversation_status as 'COMPLETED', qualification_result as 'ELIGIBLE', and transfer_to_agent as true.
"""

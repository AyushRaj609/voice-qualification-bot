# Project Case Studies and State Machine Flows

This document details the conversational logic, scripts, decision trees, and technologies used for both qualification bots in the system.

---

## Case Study 1: Lead Qualifier Voice Bot

### 1. Conversation Script
* **Bot**: "Hello! Thanks for calling. I just need to ask three quick questions. Do you own your home?" *(Greeting + Question 1 rephrased naturally by GPT-4.1 Nano)*
* **User**: "Yeah, I do." *(Normalized to YES)*
* **Bot**: "Is your renovation budget over $10,000?" *(Question 2 rephrased naturally)*
* **User**: "No, not really." *(Normalized to NO)*
* **Bot**: "Thank you for your time. Unfortunately we won't be moving forward today. Have a wonderful day." *(Outcome response rephrased naturally - Conversation Ends)*

---

### 2. Decision Logic and Flow
* **Criterion**: The user must answer **YES** to all 3 questions to qualify.
* **Questions**:
  1. Do you own your home?
  2. Is your renovation budget over $10,000?
  3. Are you planning to start within the next three months?
* **Outcomes**:
  * **All YES**: classified as a **Hot Lead** (Qualified).
  * **Any NO**: classified as **Not Qualified**.
  * **3 Failed Attempts (Unrecognized/Guardrail Violating Input)**: classified as **Failed Validation**.

---

### 3. Decision Tree Diagram

```mermaid
graph TD
    A[Start Session] --> B["Greeting & Q1: Own Home?"]
    
    B --> C{"Answer Intent?"}
    C -->|YES| D["Q2: Budget > $10k?"]
    C -->|NO| E["Outcome: Not Qualified"]
    C -->|Invalid / Guardrail| F["Attempt Count +1"]
    
    F -->|Attempts < 3| B
    F -->|Attempts = 3| G["Outcome: Failed Validation"]
    
    D --> H{"Answer Intent?"}
    H -->|YES| I["Q3: Start < 3 Months?"]
    H -->|NO| E
    H -->|Invalid / Guardrail| J["Attempt Count +1"]
    
    J -->|Attempts < 3| D
    J -->|Attempts = 3| G
    
    I --> K{"Answer Intent?"}
    K -->|YES| L["Outcome: Hot Lead"]
    K -->|NO| E
    K -->|Invalid / Guardrail| M["Attempt Count +1"]
    
    M -->|Attempts < 3| I
    M -->|Attempts = 3| G
```

---

### 4. Technologies Used
* **FastAPI Backend**: Hosts the REST endpoints and transitions state based on the deterministic state machine.
* **OpenAI GPT-4.1 Nano**: Rephrases the bot's response to make it conversational, acts as fallback normalizer, and checks safety guardrails.
* **Google Gemini STT**: Transcribes user audio files uploaded from Streamlit.
* **Google Gemini TTS**: Synthesizes natural spoken voice files from bot texts.
* **In-Memory Store**: Tracks session status, answers, and invalid counts.
* **Streamlit**: Captures microphone audio using native `st.audio_input` and plays synthesized audio using `st.audio` autoplay.

---
---

## Case Study 2: Personal Loan Eligibility Voice Bot

### 1. Conversation Script
* **Bot**: "Hello! Thank you for contacting QuickRupee. Are you a salaried employee?" *(Greeting + Question 1)*
* **User**: "Yes, correct." *(Normalized to YES)*
* **Bot**: "Is your monthly in-hand salary above ₹25,000?" *(Question 2)*
* **User**: "Absolutely." *(Normalized to YES)*
* **Bot**: "Do you currently live in a metro city such as Delhi, Mumbai or Bangalore?" *(Question 3)*
* **User**: "No, I live in Pune." *(Normalized to NO)*
* **Bot**: "Thank you for your interest. Based on your responses, you do not currently meet our eligibility requirements." *(Conversation Ends)*

---

### 2. Decision Logic and Flow
* **Criterion**: The user must answer **YES** to all 3 questions to qualify.
* **Questions**:
  1. Are you a salaried employee?
  2. Is your monthly in-hand salary above ₹25,000?
  3. Do you currently live in a metro city such as Delhi, Mumbai or Bangalore?
* **Outcomes**:
  * **All YES**: classified as **Eligible**.
  * **Any NO**: classified as **Not Eligible**.
  * **3 Failed Attempts (Unrecognized/Guardrail Violating Input)**: classified as **Failed Validation**.

---

### 3. Decision Tree Diagram

```mermaid
graph TD
    A[Start Session] --> B["Greeting & Q1: Salaried?"]
    
    B --> C{"Answer Intent?"}
    C -->|YES| D["Q2: Salary > ₹25k?"]
    C -->|NO| E["Outcome: Not Eligible"]
    C -->|Invalid / Guardrail| F["Attempt Count +1"]
    
    F -->|Attempts < 3| B
    F -->|Attempts = 3| G["Outcome: Failed Validation"]
    
    D --> H{"Answer Intent?"}
    H -->|YES| I["Q3: Metro City?"]
    H -->|NO| E
    H -->|Invalid / Guardrail| J["Attempt Count +1"]
    
    J -->|Attempts < 3| D
    J -->|Attempts = 3| G
    
    I --> K{"Answer Intent?"}
    K -->|YES| L["Outcome: Eligible"]
    K -->|NO| E
    K -->|Invalid / Guardrail| M["Attempt Count +1"]
    
    M -->|Attempts < 3| I
    M -->|Attempts = 3| G
```

---

### 4. Technologies Used
* **FastAPI Router**: Controls state checks and calculates live call duration.
* **OpenAI GPT-4.1 Nano**: Performs fallback normalization of complex sentences and runs prompt injection guardrails.
* **Google Gemini STT & TTS**: Handles speech transcription and synthesis.
* **Streamlit Layout Panels**: Segregates conversational states, chat transcripts, and settings.

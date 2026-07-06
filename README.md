# Voice Screening Assistant

A hands-free voice bot built with FastAPI and Streamlit. It manages screening conversations using LangGraph, transcribes speech with Gemini/OpenAI STT, generates replies via OpenAI GPT, and speaks them back using Gemini/OpenAI TTS.

The assistant supports two screening workflows:
1. **Home Renovation Lead Qualifier**
2. **Personal Loan Eligibility Screener**

---

## Features

- **Hands-Free Call Interface**: Web-based call widget with live visualizer. The user speaks, the bot transcribes, answers, and returns to listening.
- **Snappy Turn-Taking**: Silence detection automatically handles turn-taking, saving user speech and sending it to the backend once they pause.
- **Text & Quick Button Fallback**: Click YES/NO buttons or type custom messages anytime to interact with the bot.
- **API Key Rotation**: Automatically rotates API keys to prevent rate limits.
- **Local Guardrails**: Immediate validation filters out-of-scope prompts locally before calling APIs, saving latency and cost.

---

## Tech Stack

- **Backend**: FastAPI
- **Frontend**: Streamlit (with a custom HTML5 dialer component)
- **Orchestration**: LangGraph
- **Speech-to-Text (STT)**: Gemini 2.0 Flash / OpenAI Whisper
- **Text-to-Speech (TTS)**: Gemini 2.5 Flash / OpenAI TTS
- **Screening Engine**: OpenAI GPT models (returning structured JSON state outputs)

---

## System Architecture

```
   ┌──────────────────────────────────────────────────────────┐
   │                        Streamlit                         │
   │                        Frontend                          │
   └───────────┬───────────────────────────▲──────────────────┘
                │                           │
         WebM Audio Payload          Polished Audio payload
        (POST /session/answer)        (base64 WAV string)
                │                           │
    ┌───────────▼───────────────────────────┴──────────────────┐
    │                         FastAPI                          │
    │                         Backend                          │
    │                                                          │
    │   ┌───────────────┐  ┌──────────────────┐  ┌──────────┐  │
    │   │  APIs Router  │  │  LangGraph Engine│  │  Speech  │  │
    │   └───────────────┘  └──────────────────┘  └──────────┘  │
    │   ┌───────────────┐  ┌──────────────────┐  ┌──────────┐  │
    │   │  OpenAI LLM   │  │  API Key Manager │  │ Session  │  │
    │   └───────────────┘  └──────────────────┘  └──────────┘  │
    └──────────────────────────────────────────────────────────┘
```

### How It Works

1. **Start**: User clicks **Start Hands-Free Call**. The frontend requests microphone access.
2. **Greeting**: The backend initializes the session, generates the greeting text, synthesizes it to speech, and plays it.
3. **Listen**: The frontend starts recording microphone input, tracking volume levels dynamically.
4. **Answer**: Once the user stops speaking (silence detected), the audio is recorded as a WebM file and sent to the backend.
5. **Orchestration**:
   - The backend transcribes the audio using the active Gemini API key.
   - Local guardrails check the text for off-topic/malicious prompts.
   - The transcript is processed by the LangGraph engine.
   - The LLM updates the screening state (e.g., active, finished) and generates the response.
6. **Speak**: The backend synthesizes the reply into WAV audio and returns it. The frontend plays the audio and resumes listening automatically.

---

## Folder Structure

```
├── app/
│   ├── api/             # REST endpoints (start, answer, end, status)
│   ├── core/            # ConfigManager, logging utilities
│   ├── engine/          # LangGraph orchestrator graph definition
│   ├── llm/             # OpenAI client and structured JSON interface
│   ├── models/          # Pydantic validation schemas
│   ├── prompts/         # Screening criteria and system prompts templates
│   ├── sessions/        # Thread-safe SessionStore
│   ├── speech/          # Gemini/OpenAI STT & TTS clients and key rotator
│   └── utils/           # Audio formatting helpers
│
├── requirements.txt     # Python dependencies
├── .env.example         # Template configuration env
├── run.py               # Dual-process startup runner
└── streamlit_app.py     # Streamlit application dashboard
```

---

## Installation & Running

### 1. Setup Environment
Ensure Python 3.11+ is installed.
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Credentials
Copy `.env.example` to `.env` and fill in your keys:
```bash
cp .env.example .env
```
Provide the required keys:
```ini
OPENAI_API_KEY=sk-proj-YOUR-KEY
GEMINI_API_KEY=AQ.YOUR-PRIMARY-KEY
OPENAI_MODEL=gpt-4.1-nano
GEMINI_STT_MODEL=gemini-2.0-flash
GEMINI_TTS_MODEL=gemini-2.5-flash-preview-tts
```

### 3. Run the System
Start the services:
```bash
python run.py
```
- **FastAPI backend** running on `http://localhost:8000`
- **Streamlit frontend** running on `http://localhost:8501`

Open `http://localhost:8501` in your browser.

---

## Future Scope

To lower latency and improve scalability for production-grade use, the following enhancements can be made:

### 1. WebSocket / WebRTC Streaming
Replace HTTP polling with bidirectional audio streaming using WebSocket or WebRTC (e.g. Gemini Multimodal Live API). This eliminates connection overhead and file-encoding delays.

### 2. Barge-in / Interruption Support
Add audio playback interruption handling so if the user speaks while the bot is talking, the bot stops playing audio immediately.

### 3. Neural Server-Side VAD
Integrate specialized server-side voice activity detection (like Silero VAD) to handle breathing, background noises, and keyboard typing more accurately than client-side volume thresholding.

### 4. Distributed Session Cache
Move from in-memory session storage to Redis to support horizontal scaling across multiple application nodes.

---

## Testing

To run the automated validation tests:
```bash
.venv/bin/python app/scratch/test_assistant.py
```

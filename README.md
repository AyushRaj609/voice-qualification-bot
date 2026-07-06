# 🎙️ Voice Screening Assistant (LangGraph-orchestrated)

An interview-quality, natural conversational Voice AI screening agent built in Python using **LangGraph** orchestration, **Gemini STT/TTS**, and **GPT-4.1 Nano** structured JSON outputs.

This system contains two independent workflows: a **Home Renovation Lead Qualifier** and a **Personal Loan Eligibility Screener**. It implements continuous, hands-free conversation with single-click start, proactive status states (listening/thinking/speaking), and local safety guardrail enforcement.

---

## 🛠️ Tech Stack & Integrations

- **Backend**: FastAPI (Python 3.11)
- **Frontend**: Streamlit (custom iframe HTML5 dialer component)
- **Orchestration**: **LangGraph** (managing conversation loops and routing nodes)
- **Speech-to-Text (STT)**: Google Gemini 2.0 Flash (`google-genai` SDK) with automatic API key rotation and OpenAI Whisper fallback.
- **Text-to-Speech (TTS)**: Google Gemini 2.5 Flash (`gemini-2.5-flash-preview-tts` model) with auto-rotational keys and OpenAI TTS fallback.
- **Conversation LLM**: OpenAI GPT-4.1 Nano returning structured JSON payloads containing conversation states, replies, qualification decisions, and reasonings.
- **Safety Guardrails**: Fast local keyword checks intercepting off-topic prompts or system injections immediately without API costs.

---

## 📐 Architecture & Flow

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
   │   │  (Endpoints)  │  │  (Orchestrator)  │  │  STT/TTS │  │
   │   └───────────────┘  └──────────────────┘  └──────────┘  │
   │   ┌───────────────┐  ┌──────────────────┐  ┌──────────┐  │
   │   │  OpenAI LLM   │  │  API Key Manager │  │ Session  │  │
   │   │ (Structured)  │  │  (Rotation List) │  │  Store   │  │
   │   └───────────────┘  └──────────────────┘  └──────────┘  │
   └──────────────────────────────────────────────────────────┘
```

### Flow Walkthrough
1. **Start**: User clicks **Start Hands-Free Call**. Frontend requests microphone access and launches a persistent connection.
2. **Greeting**: The backend initiates the session, fetches the conversational greeting, synthesizes TTS audio, and sends it to the frontend.
3. **Listen**: Frontend starts capturing mic input. It runs a local Web Audio Analyser (VAD) to monitor audio volume.
4. **Snappy Turn-Taking**: If the user finishes speaking and a pause of **400ms** is detected, the recorder stops, packages the audio chunks as a `.webm` file, and posts it to the backend.
5. **Processing & Orchestration**:
   - Backend decodes the `.webm` audio and transcribes it using the active Gemini API key (falling back to backup keys on 429 quota exceptions, and then to Whisper).
   - The transcript is processed by the local safety guardrail checker.
   - The verified text and conversation history are passed into the **LangGraph Orchestrator**.
   - The LLM node generates a structured JSON output specifying the next response and the session state (`ACTIVE` or `COMPLETED`).
6. **Speak**: The backend converts the assistant reply into WAV audio and returns it. The frontend immediately plays it and returns to the listening state automatically.

---

## 📂 Folder Structure

```
├── app/
│   ├── api/             # REST endpoints (start, answer, end, get)
│   ├── core/            # ConfigManager, logging utilities
│   ├── engine/          # LangGraph orchestrator graph definition
│   ├── llm/             # OpenAI client and structured JSON interface
│   ├── models/          # Pydantic schema validation models
│   ├── prompts/         # Screening criteria and system prompts templates
│   ├── sessions/        # Thread-safe SessionStore
│   ├── speech/          # Gemini/OpenAI STT & TTS clients and Key Rotator
│   ├── utils/           # Audio formatting helpers
│   ├── config.py        # Obsolete configurations (retained for backward compat)
│   └── main.py          # FastAPI application initialization
│
├── requirements.txt     # Dependencies (FastAPI, Streamlit, google-genai, openai, langgraph)
├── .env.example         # Template configuration env
├── run.py               # Dual-process startup runner
└── streamlit_app.py     # Streamlit application dashboard
```

---

## 🚀 Installation & Running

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
Start the servers:
```bash
python run.py
```
- **FastAPI backend** running on `http://localhost:8000`
- **Streamlit frontend** running on `http://localhost:8501`

Open `http://localhost:8501` in your browser.

---

## 🔮 Future Scope & Roadmap

To evolve this voice assistant into a near-zero latency, production-grade product, we plan to implement the following scopes:

### 1. Bidirectional WebRTC / WebSocket Streaming
- **Current**: HTTP polling-based audio upload/download cycles.
- **Future**: Replace HTTP endpoints with a persistent WebRTC audio track or WebSocket connection using the **Gemini Multimodal Live API**. This allows audio bytes to stream bidirectionally in real-time, eliminating file creation and connection establishment delays entirely.

### 2. Real-Time Interruption (Barge-In)
- **Current**: User must wait for the bot's synthesized audio to finish playing before speaking again.
- **Future**: Hook into the Gemini Live API's `server_content.interrupted` events. The client will monitor the local mic, and if the user speaks while the bot is speaking, it will instantly cancel the current playback and discard the remaining audio queue.

### 3. Advanced Server-Side Voice Activity Detection (VAD)
- **Current**: JavaScript client-side root-mean-square (RMS) energy threshold checks.
- **Future**: Integrate server-side neural VAD engines (like **Silero VAD** or WebRTCVAD). These filters detect human voice frequencies specifically (rejecting keyboard typing, breathing, and background murmurs) and adjust silence windows dynamically based on speaking pace.

### 4. Distributed Redis Session Caching
- **Current**: In-memory Python dictionaries (`SessionStore`).
- **Future**: Transition to a distributed Redis cluster to hold active conversation histories, state graphs, and lock structures. This enables horizontal scaling to support thousands of concurrent calls across multiple backend workers.

---

## 🧪 Testing and Verification

To run the automated validation tests checking LangGraph nodes, guardrail interceptions, and API key rotators:
```bash
.venv/bin/python app/scratch/test_assistant.py
```

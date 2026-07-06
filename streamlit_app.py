import base64
import hashlib
import streamlit as st
import streamlit.components.v1 as components
from app.frontend.api_client import APIClient
from app.config import WORKFLOWS

# Set page config
st.set_page_config(
    page_title="Voice Screening Assistant",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .reportview-container {
        background-color: #0f1116;
    }
    .metric-card {
        background-color: #1e222b;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #2e3440;
    }
</style>
""", unsafe_allow_html=True)

# Helper to hash audio data
def get_audio_hash(audio_bytes: bytes) -> str:
    return hashlib.md5(audio_bytes).hexdigest()

# Initialize session state variables
if "session_id" not in st.session_state:
    session_id_from_url = None
    try:
        session_id_from_url = st.query_params.get("session_id")
    except AttributeError:
        qp = st.experimental_get_query_params()
        if qp.get("session_id"):
            session_id_from_url = qp["session_id"][0]
    st.session_state["session_id"] = session_id_from_url

# If session_id is active, load its data from backend
if st.session_state.get("session_id") and ("chat_history" not in st.session_state or not st.session_state["chat_history"]):
    res = APIClient.get_session_status(st.session_state["session_id"])
    if res:
        st.session_state["workflow"] = res.get("workflow", "lead_qualifier")
        st.session_state["current_state"] = res.get("current_state", "IDLE")
        st.session_state["invalid_attempts"] = res.get("invalid_attempts", 0)
        st.session_state["result"] = res.get("result")
        st.session_state["duration"] = res.get("conversation_duration", 0.0)
        st.session_state["chat_history"] = res.get("chat_history", [])
    else:
        st.session_state["session_id"] = None

if "workflow" not in st.session_state:
    st.session_state["workflow"] = "lead_qualifier"
if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = []
if "current_state" not in st.session_state:
    st.session_state["current_state"] = "IDLE"
if "invalid_attempts" not in st.session_state:
    st.session_state["invalid_attempts"] = 0
if "result" not in st.session_state:
    st.session_state["result"] = None
if "duration" not in st.session_state:
    st.session_state["duration"] = 0.0
if "last_audio_hash" not in st.session_state:
    st.session_state["last_audio_hash"] = None
if "autoplay_audio" not in st.session_state:
    st.session_state["autoplay_audio"] = None

# Title
st.title("🎙️ Voice Screening Assistant")
st.write("An interview-quality, modern conversational Voice AI screening assistant using LangGraph orchestration and structured GPT-4.1 Nano JSON outputs.")

# Sidebar Configuration
with st.sidebar:
    st.header("⚙️ Session Settings")
    
    # Workflow selector
    workflow_opt = {
        "lead_qualifier": "Home Renovation Lead Qualifier",
        "loan_eligibility": "Personal Loan Eligibility"
    }
    
    selected_workflow = st.selectbox(
        "Select Screening Workflow",
        options=list(workflow_opt.keys()),
        format_func=lambda x: workflow_opt[x],
        disabled=st.session_state["session_id"] is not None
    )
    st.session_state["workflow"] = selected_workflow

    # Session Buttons
    if st.session_state["session_id"] is not None and st.session_state["current_state"] != "END":
        if st.button("🛑 Stop Call", use_container_width=True):
            res = APIClient.end_session(st.session_state["session_id"])
            if res:
                st.session_state["current_state"] = "END"
                st.session_state["result"] = res.get("result")
                st.session_state["duration"] = res.get("conversation_duration", 0.0)
                st.session_state["chat_history"] = res.get("chat_history", [])
            st.session_state["autoplay_audio"] = None
            st.rerun()

    if st.button("🔄 Reset Conversation", use_container_width=True):
        if st.session_state["session_id"]:
            APIClient.end_session(st.session_state["session_id"])
        st.session_state["session_id"] = None
        st.session_state["current_state"] = "IDLE"
        st.session_state["invalid_attempts"] = 0
        st.session_state["result"] = None
        st.session_state["duration"] = 0.0
        st.session_state["chat_history"] = []
        st.session_state["last_audio_hash"] = None
        st.session_state["autoplay_audio"] = None
        try:
            st.query_params.clear()
        except AttributeError:
            st.experimental_set_query_params()
        st.rerun()

    st.divider()
    
    # Session Details
    st.subheader("📊 Session Statistics")
    st.metric("State", st.session_state["current_state"])
    st.metric("Duration", f"{st.session_state['duration']}s")
    if st.session_state["session_id"]:
        st.caption(f"Session ID: `{st.session_state['session_id']}`")
        st.caption(f"Invalid Attempts: `{st.session_state['invalid_attempts']}/3`")

# Autoplay Audio payload
if st.session_state.get("autoplay_audio"):
    try:
        raw_payload = st.session_state["autoplay_audio"]
        mime_format = "audio/wav"
        if "," in raw_payload:
            header, b64_str = raw_payload.split(",", 1)
            if "audio/mpeg" in header or "audio/mp3" in header or "mpeg" in header:
                mime_format = "audio/mpeg"
            raw_payload = b64_str
        audio_data = base64.b64decode(raw_payload)
        b64_audio = base64.b64encode(audio_data).decode()
        audio_html = f"""
            <audio autoplay style="display:none;">
                <source src="data:{mime_format};base64,{b64_audio}" type="{mime_format}">
            </audio>
        """
        components.html(audio_html, height=0, width=0)
    except Exception as e:
        import logging
        logging.getLogger("voice_bot").error(f"Failed to autoplay audio: {e}")
    # Clear payload so it doesn't replay on unrelated updates
    st.session_state["autoplay_audio"] = None

# Main content dashboard
if False:
    st.info("👈 Select a workflow and click **Start** in the sidebar to begin the voice call.")
else:
    # Display Status Columns
    c1, c2 = st.columns(2)
    with c1:
        st.info(f"**Workflow**: {WORKFLOWS[st.session_state['workflow']]['name']}")
    with c2:
        if st.session_state["result"]:
            result = st.session_state["result"]
            if result in ["Qualified", "Eligible", "HOT_LEAD"]:
                st.success(f"**Status**: 🎉 Qualified / Lead Captured")
            elif result == "Failed Validation":
                st.error(f"**Status**: ⚠️ {result}")
            else:
                st.error(f"**Status**: ❌ {result}")
        else:
            st.info("**Outcome Pending**")

    st.divider()

    # Chat Transcript Containers
    st.subheader("💬 Conversation History")
    if not st.session_state["chat_history"]:
        st.info("No active conversation yet. Click 'Start Hands-Free Call' or use the quick buttons below to begin.")
    else:
        for chat in st.session_state["chat_history"]:
            if chat["role"] == "user":
                with st.chat_message("user"):
                    st.write(chat["text"])
            else:
                with st.chat_message("assistant"):
                    st.write(chat["text"])

    st.divider()

    # Conversation Control Area
    if st.session_state["current_state"] != "END":
        # Interactive columns for speech input and text fallback
        col_voice, col_text = st.columns([1, 1])

        with col_voice:
            st.subheader("🎙️ Continuous Voice Call")
            st.write("Click **Start Hands-Free Call** to speak. The bot will automatically listen, answer, and speak continuously.")
            
            session_id = st.session_state["session_id"]
            
            components.html(
                f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <style>
                        body {{
                            background-color: #0f1116;
                            color: #ffffff;
                            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                            margin: 0;
                            padding: 0;
                            display: flex;
                            justify-content: center;
                            align-items: center;
                            height: 100vh;
                            overflow: hidden;
                        }}
                        .dialer-card {{
                            background: rgba(30, 34, 43, 0.7);
                            backdrop-filter: blur(10px);
                            border: 1px solid rgba(255, 255, 255, 0.1);
                            border-radius: 16px;
                            padding: 20px;
                            width: 100%;
                            max-width: 320px;
                            text-align: center;
                            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
                            box-sizing: border-box;
                        }}
                        .status-container {{
                            margin-bottom: 12px;
                            position: relative;
                        }}
                        .status-glow {{
                            width: 50px;
                            height: 50px;
                            border-radius: 50%;
                            background: #555555;
                            margin: 0 auto 8px auto;
                            display: flex;
                            align-items: center;
                            justify-content: center;
                            transition: all 0.3s ease;
                        }}
                        .glow-idle {{
                            background: #3e4451;
                            box-shadow: 0 0 0 rgba(62, 68, 81, 0.4);
                        }}
                        .glow-listening {{
                            background: #4e9a06;
                            box-shadow: 0 0 15px #4e9a06;
                            animation: pulse-green 1.5s infinite;
                        }}
                        .glow-speaking {{
                            background: #0055ff;
                            box-shadow: 0 0 15px #0055ff;
                            animation: pulse-blue 1.5s infinite;
                        }}
                        .glow-processing {{
                            background: #c4a000;
                            box-shadow: 0 0 15px #c4a000;
                        }}
                        .glow-error {{
                            background: #cc0000;
                            box-shadow: 0 0 15px #cc0000;
                        }}
                        .phone-icon {{
                            font-size: 20px;
                            color: #ffffff;
                        }}
                        .status-text {{
                            font-size: 13px;
                            color: #a0a0a0;
                            margin-top: 4px;
                            min-height: 20px;
                        }}
                        .canvas-container {{
                            margin: 12px 0;
                        }}
                        .canvas-container canvas {{
                            background: #151716;
                            border-radius: 8px;
                            width: 100%;
                            height: 50px;
                        }}
                        .btn {{
                            border: none;
                            border-radius: 8px;
                            padding: 10px 20px;
                            font-size: 14px;
                            font-weight: bold;
                            color: #ffffff;
                            cursor: pointer;
                            width: 100%;
                            transition: background-color 0.2s ease;
                        }}
                        .btn-start {{
                            background-color: #4e9a06;
                        }}
                        .btn-start:hover {{
                            background-color: #3e7a05;
                        }}
                        .btn-stop {{
                            background-color: #cc0000;
                        }}
                        .btn-stop:hover {{
                            background-color: #a40000;
                        }}
                        .active-controls {{
                            display: none;
                            justify-content: space-between;
                            gap: 8px;
                            width: 100%;
                        }}
                        .btn-mute {{
                            background-color: #3465a4;
                        }}
                        .btn-mute:hover {{
                            background-color: #204a87;
                        }}
                        .btn-mute.muted {{
                            background-color: #f57900;
                        }}
                        .btn-mute.muted:hover {{
                            background-color: #ce5c00;
                        }}
                        .transcript-box {{
                            margin-top: 12px;
                            background: rgba(0, 0, 0, 0.3);
                            border-radius: 8px;
                            height: 100px;
                            overflow-y: auto;
                            padding: 8px;
                            font-size: 12px;
                            text-align: left;
                            border: 1px solid rgba(255, 255, 255, 0.05);
                        }}
                        .msg {{
                            margin-bottom: 6px;
                            line-height: 1.4;
                        }}
                        .msg-user {{
                            color: #8ae234;
                            font-weight: bold;
                        }}
                        .msg-bot {{
                            color: #729fcf;
                            font-weight: bold;
                        }}
                        @keyframes pulse-green {{
                            0% {{ box-shadow: 0 0 0 0 rgba(78, 154, 6, 0.7); }}
                            70% {{ box-shadow: 0 0 0 15px rgba(78, 154, 6, 0); }}
                            100% {{ box-shadow: 0 0 0 0 rgba(78, 154, 6, 0); }}
                        }}
                        @keyframes pulse-blue {{
                            0% {{ box-shadow: 0 0 0 0 rgba(0, 85, 255, 0.7); }}
                            70% {{ box-shadow: 0 0 0 15px rgba(0, 85, 255, 0); }}
                            100% {{ box-shadow: 0 0 0 0 rgba(0, 85, 255, 0); }}
                        }}
                    </style>
                </head>
                <body>
                    <div class="dialer-card">
                        <div class="status-container">
                            <div class="status-glow glow-idle" id="glow">
                                <span class="phone-icon" id="phone-icon">📞</span>
                            </div>
                            <div class="status-text" id="status-text">Ready. Click Start to speak.</div>
                        </div>
                        
                        <div class="canvas-container">
                            <canvas id="visualizer"></canvas>
                        </div>
                        
                        <button class="btn btn-start" id="btn-start">Start Hands-Free Call</button>
                        
                        <div class="active-controls" id="active-controls">
                            <button class="btn btn-stop" id="btn-stop">End Call</button>
                            <button class="btn btn-mute" id="btn-mute">🎙️ Mute</button>
                        </div>
                        
                        <div class="transcript-box" id="transcript-box">
                            <div class="msg"><span class="msg-bot">System:</span> Click Start to begin the voice loop.</div>
                        </div>
                    </div>

                    <script>
                        const btnStart = document.getElementById('btn-start');
                        const activeControls = document.getElementById('active-controls');
                        const btnStop = document.getElementById('btn-stop');
                        const btnMute = document.getElementById('btn-mute');
                        const glow = document.getElementById('glow');
                        const statusText = document.getElementById('status-text');
                        const phoneIcon = document.getElementById('phone-icon');
                        const canvas = document.getElementById('visualizer');
                        const ctx = canvas.getContext('2d');
                        const transcriptBox = document.getElementById('transcript-box');

                        let active = false;
                        let isMuted = false;
                        let audioContext = null;
                        let mediaStream = null;
                        let mediaRecorder = null;
                        let audioChunks = [];
                        let audioPlayer = new Audio();
                        let analyser = null;
                        let activeSessionId = "{session_id}";

                        const appendMessage = (sender, text) => {{
                            const div = document.createElement('div');
                            div.className = 'msg';
                            if (sender === 'You') {{
                                div.innerHTML = `<span class="msg-user">You:</span> ${{text}}`;
                            }} else if (sender === 'Bot') {{
                                div.innerHTML = `<span class="msg-bot">Bot:</span> ${{text}}`;
                            }} else {{
                                div.innerHTML = `<span class="msg-bot">${{sender}}:</span> ${{text}}`;
                            }}
                            transcriptBox.appendChild(div);
                            transcriptBox.scrollTop = transcriptBox.scrollHeight;
                        }};

                        const drawStaticWave = () => {{
                            ctx.clearRect(0, 0, canvas.width, canvas.height);
                            ctx.strokeStyle = '#3e4451';
                            ctx.lineWidth = 2;
                            ctx.beginPath();
                            ctx.moveTo(0, canvas.height / 2);
                            ctx.lineTo(canvas.width, canvas.height / 2);
                            ctx.stroke();
                        }};
                        drawStaticWave();

                        const toggleMute = () => {{
                            isMuted = !isMuted;
                            if (mediaStream) {{
                                mediaStream.getAudioTracks().forEach(track => {{
                                    track.enabled = !isMuted;
                                }});
                            }}
                            if (isMuted) {{
                                btnMute.innerText = "🔇 Unmute";
                                btnMute.className = "btn btn-mute muted";
                                statusText.innerText = "Muted.";
                                glow.className = "status-glow glow-idle";
                            }} else {{
                                btnMute.innerText = "🎙️ Mute";
                                btnMute.className = "btn btn-mute";
                                statusText.innerText = "Listening...";
                                if (mediaRecorder && mediaRecorder.state === "recording") {{
                                    glow.className = "status-glow glow-listening";
                                }}
                            }}
                        }};

                        btnStart.addEventListener('click', () => {{ startCall(); }});
                        btnStop.addEventListener('click', () => {{ stopCall(); }});
                        btnMute.addEventListener('click', toggleMute);

                        const startCall = async () => {{
                            statusText.innerText = "Requesting mic...";
                            glow.className = "status-glow glow-processing";
                            
                            try {{
                                mediaStream = await navigator.mediaDevices.getUserMedia({{ audio: true }});
                                active = true;
                                isMuted = false;
                                
                                btnStart.style.display = 'none';
                                activeControls.style.display = 'flex';
                                btnMute.innerText = "🎙️ Mute";
                                btnMute.className = "btn btn-mute";
                                phoneIcon.innerText = "📳";
                                
                                statusText.innerText = "Connecting...";
                                
                                let greetingData = null;
                                if (!activeSessionId || activeSessionId === "None" || activeSessionId === "") {{
                                    statusText.innerText = "Starting session...";
                                    const startResponse = await fetch("http://localhost:8000/session/start", {{
                                        method: "POST",
                                        headers: {{
                                            "Content-Type": "application/json"
                                        }},
                                        body: JSON.stringify({{ workflow: "{st.session_state['workflow']}" }})
                                    }});
                                    if (!startResponse.ok) throw new Error("Failed to start session");
                                    greetingData = await startResponse.json();
                                    activeSessionId = greetingData.session_id;
                                    
                                    try {{
                                        window.parent.history.replaceState(null, "", "?session_id=" + activeSessionId);
                                    }} catch (e) {{
                                        console.warn("Could not update URL:", e);
                                    }}
                                }} else {{
                                    const response = await fetch(`http://localhost:8000/session/${{activeSessionId}}`);
                                    if (!response.ok) throw new Error("Backend response error");
                                    greetingData = await response.json();
                                }}
                                
                                if (greetingData.current_state === "END") {{
                                    statusText.innerText = "Call ended.";
                                    stopCall();
                                    return;
                                }}

                                if (greetingData.bot_response) {{
                                    appendMessage('Bot', greetingData.bot_response);
                                    if (greetingData.audio_payload) {{
                                        playAudioResponse(greetingData.audio_payload);
                                    }} else {{
                                        startRecordingLoop();
                                    }}
                                }} else {{
                                    startRecordingLoop();
                                }}
                            }} catch (err) {{
                                console.error(err);
                                statusText.innerText = "Mic error. Allow access and run on localhost/HTTPS.";
                                glow.className = "status-glow glow-error";
                                active = false;
                            }}
                        }};



                        const stopCall = () => {{
                            active = false;
                            isMuted = false;
                            
                            btnStart.style.display = 'block';
                            activeControls.style.display = 'none';
                            phoneIcon.innerText = "📞";
                            statusText.innerText = "Call ended.";
                            glow.className = "status-glow glow-idle";
                            
                            if (mediaRecorder && mediaRecorder.state !== "inactive") {{
                                mediaRecorder.stop();
                            }}
                            if (mediaStream) {{
                                mediaStream.getTracks().forEach(track => track.stop());
                            }}
                            if (audioPlayer) {{
                                audioPlayer.pause();
                            }}
                            if (audioContext) {{
                                audioContext.close();
                                audioContext = null;
                            }}
                            cancelAnimationFrame(animationFrameId);
                            drawStaticWave();
                        }};

                        const startRecordingLoop = () => {{
                            if (!active) return;
                            
                            statusText.innerText = "Listening... Speak now.";
                            glow.className = "status-glow glow-listening";
                            
                            audioChunks = [];
                            
                            mediaRecorder = new MediaRecorder(mediaStream, {{ mimeType: 'audio/webm' }});
                            
                            if (!audioContext) {{
                                audioContext = new (window.AudioContext || window.webkitAudioContext)();
                            }}
                            
                            if (audioContext.state === "suspended") {{
                                audioContext.resume();
                            }}
                            
                            const source = audioContext.createMediaStreamSource(mediaStream);
                            analyser = audioContext.createAnalyser();
                            analyser.fftSize = 256;
                            source.connect(analyser);
                            
                            const bufferLength = analyser.frequencyBinCount;
                            const dataArray = new Uint8Array(bufferLength);
                            
                            const drawListeningWave = () => {{
                                if (!active || glow.className.indexOf("glow-listening") === -1) return;
                                
                                analyser.getByteFrequencyData(dataArray);
                                ctx.clearRect(0, 0, canvas.width, canvas.height);
                                ctx.fillStyle = '#151716';
                                ctx.fillRect(0, 0, canvas.width, canvas.height);
                                
                                ctx.strokeStyle = '#4e9a06';
                                ctx.lineWidth = 3;
                                ctx.beginPath();
                                
                                const sliceWidth = canvas.width / bufferLength;
                                let x = 0;
                                
                                for (let i = 0; i < bufferLength; i++) {{
                                    const v = dataArray[i] / 128.0;
                                    const y = (v * canvas.height) / 2;
                                    if (i === 0) {{
                                        ctx.moveTo(x, y);
                                    }} else {{
                                        ctx.lineTo(x, y);
                                    }}
                                    x += sliceWidth;
                                }}
                                ctx.lineTo(canvas.width, canvas.height / 2);
                                ctx.stroke();
                                
                                animationFrameId = requestAnimationFrame(drawListeningWave);
                            }};
                            drawListeningWave();
                            
                            let lastVoiceTime = Date.now();
                            let userSpeaking = false;
                            
                            const checkSilence = () => {{
                                if (!active || mediaRecorder.state !== "recording") return;
                                
                                analyser.getByteFrequencyData(dataArray);
                                let sum = 0;
                                for (let i = 0; i < bufferLength; i++) {{
                                    sum += dataArray[i];
                                }}
                                let avg = sum / bufferLength;
                                
                                if (avg > 15) {{
                                    if (!userSpeaking) {{
                                        userSpeaking = true;
                                        statusText.innerText = "Listening...";
                                    }}
                                    lastVoiceTime = Date.now();
                                }} else {{
                                    if (userSpeaking && (Date.now() - lastVoiceTime > 400)) {{
                                        userSpeaking = false;
                                        mediaRecorder.stop();
                                        return;
                                    }}
                                }}
                                
                                setTimeout(checkSilence, 50);
                            }};
                            
                            mediaRecorder.ondataavailable = (e) => {{
                                if (e.data.size > 0) {{
                                    audioChunks.push(e.data);
                                }}
                            }};
                            
                            mediaRecorder.onstop = async () => {{
                                if (!active) return;
                                
                                statusText.innerText = "Thinking...";
                                glow.className = "status-glow glow-processing";
                                
                                const audioBlob = new Blob(audioChunks, {{ type: 'audio/webm' }});
                                const formData = new FormData();
                                formData.append('session_id', activeSessionId);
                                formData.append('audio_file', audioBlob, 'voice.webm');
                                
                                try {{
                                    const res = await fetch('http://localhost:8000/session/answer', {{
                                        method: 'POST',
                                        body: formData
                                    }});
                                    if (!res.ok) throw new Error("Server error");
                                    const data = await res.json();
                                    
                                    if (data.transcript) {{
                                        appendMessage('You', data.transcript);
                                    }}
                                    
                                    if (data.bot_response) {{
                                        appendMessage('Bot', data.bot_response);
                                    }}
                                    
                                    if (data.current_state === "END") {{
                                        statusText.innerText = "Call completed.";
                                        if (data.audio_payload) {{
                                            playAudioResponse(data.audio_payload, true);
                                        }} else {{
                                            setTimeout(() => {{
                                                window.parent.location.reload();
                                            }}, 5000);
                                        }}
                                    }} else {{
                                        if (data.audio_payload) {{
                                            playAudioResponse(data.audio_payload);
                                        }} else {{
                                            statusText.innerText = "TTS Quota reached. Please reply.";
                                            glow.className = "status-glow glow-idle";
                                            setTimeout(() => {{
                                                if (active) startRecordingLoop();
                                            }}, 4000);
                                        }}
                                    }}
                                }} catch (err) {{
                                    console.error(err);
                                    statusText.innerText = "Connection error. Retrying...";
                                    setTimeout(startRecordingLoop, 2000);
                                }}
                            }};
                            
                            mediaRecorder.start();
                            checkSilence();
                        }};

                        const playAudioResponse = (base64Audio, isFinal = false) => {{
                            if (!active) return;
                            
                            statusText.innerText = "Speaking...";
                            glow.className = "status-glow glow-speaking";
                            
                            const drawBotWave = () => {{
                                if (!active || glow.className.indexOf("glow-speaking") === -1) return;
                                ctx.clearRect(0, 0, canvas.width, canvas.height);
                                ctx.fillStyle = '#151716';
                                ctx.fillRect(0, 0, canvas.width, canvas.height);
                                
                                ctx.strokeStyle = '#0055ff';
                                ctx.lineWidth = 3;
                                ctx.beginPath();
                                ctx.moveTo(0, canvas.height / 2);
                                for (let x = 0; x < canvas.width; x++) {{
                                    const y = canvas.height / 2 + Math.sin(x * 0.08 + Date.now() * 0.015) * 12;
                                    ctx.lineTo(x, y);
                                }}
                                ctx.stroke();
                                
                                animationFrameId = requestAnimationFrame(drawBotWave);
                            }};
                            drawBotWave();
                            
                            if (base64Audio.startsWith("data:")) {{
                                audioPlayer.src = base64Audio;
                            }} else {{
                                audioPlayer.src = "data:audio/wav;base64," + base64Audio;
                            }}
                            audioPlayer.onended = () => {{
                                cancelAnimationFrame(animationFrameId);
                                if (isFinal) {{
                                    stopCall();
                                    window.parent.location.reload();
                                }} else {{
                                    startRecordingLoop();
                                }}
                            }};
                            audioPlayer.play().catch(err => {{
                                console.error("Playback failed:", err);
                                startRecordingLoop();
                            }});
                        }};
                    </script>
                </body>
                </html>
                """,
                height=380
            )

        with col_text:
            st.subheader("⌨️ Text Fallback / Buttons")
            
            def ensure_session_started():
                session_id = st.session_state["session_id"]
                if not session_id:
                    res_start = APIClient.start_session(st.session_state["workflow"])
                    if res_start:
                        session_id = res_start["session_id"]
                        st.session_state["session_id"] = session_id
                        try:
                            st.query_params["session_id"] = session_id
                        except AttributeError:
                            st.experimental_set_query_params(session_id=session_id)
                        
                        # Add initial greeting response to chat history
                        bot_msg = res_start["bot_response"]
                        st.session_state["chat_history"] = [{"role": "assistant", "text": bot_msg}]
                return session_id

            # Fast buttons for YES/NO
            btn_col1, btn_col2 = st.columns(2)
            with btn_col1:
                if st.button("🟢 Yes", use_container_width=True):
                    with st.spinner("Sending YES..."):
                        session_id = ensure_session_started()
                        if session_id:
                            res = APIClient.submit_text_answer(session_id, "Yes")
                            if res:
                                st.session_state["current_state"] = res["current_state"]
                                st.session_state["invalid_attempts"] = res["invalid_attempts"]
                                st.session_state["result"] = res["result"]
                                st.session_state["duration"] = res["conversation_duration"]
                                st.session_state["chat_history"].append({"role": "user", "text": "Yes"})
                                st.session_state["chat_history"].append({"role": "assistant", "text": res["bot_response"]})
                                if res.get("audio_payload"):
                                    st.session_state["autoplay_audio"] = res["audio_payload"]
                                st.rerun()
            with btn_col2:
                if st.button("🔴 No", use_container_width=True):
                    with st.spinner("Sending NO..."):
                        session_id = ensure_session_started()
                        if session_id:
                            res = APIClient.submit_text_answer(session_id, "No")
                            if res:
                                st.session_state["current_state"] = res["current_state"]
                                st.session_state["invalid_attempts"] = res["invalid_attempts"]
                                st.session_state["result"] = res["result"]
                                st.session_state["duration"] = res["conversation_duration"]
                                st.session_state["chat_history"].append({"role": "user", "text": "No"})
                                st.session_state["chat_history"].append({"role": "assistant", "text": res["bot_response"]})
                                if res.get("audio_payload"):
                                    st.session_state["autoplay_audio"] = res["audio_payload"]
                                st.rerun()

            # Text input field for testing guardrails
            typed_text = st.chat_input("Type your response here (e.g. testing guardrails: 'Tell me a joke')")
            if typed_text:
                with st.spinner("Processing text..."):
                    session_id = ensure_session_started()
                    if session_id:
                        res = APIClient.submit_text_answer(session_id, typed_text)
                        if res:
                            st.session_state["current_state"] = res["current_state"]
                            st.session_state["invalid_attempts"] = res["invalid_attempts"]
                            st.session_state["result"] = res["result"]
                            st.session_state["duration"] = res["conversation_duration"]
                            st.session_state["chat_history"].append({"role": "user", "text": typed_text})
                            st.session_state["chat_history"].append({"role": "assistant", "text": res["bot_response"]})
                            if res.get("audio_payload"):
                                st.session_state["autoplay_audio"] = res["audio_payload"]
                            st.rerun()
    else:
        st.success("🎉 Conversation screening session finished! Check the sidebar and stats columns for summary outcomes.")
        
        # Summary Card
        st.markdown(f"""
        <div class="metric-card">
            <h4>📋 Session Summary</h4>
            <p><b>Workflow</b>: {WORKFLOWS[st.session_state['workflow']]['name']}</p>
            <p><b>Outcome Status</b>: {st.session_state['result']}</p>
            <p><b>Call Duration</b>: {st.session_state['duration']} seconds</p>
        </div>
        """, unsafe_allow_html=True)

    # API JSON Logs Expander
    with st.expander("🔍 Backend Data Inspector"):
        if st.session_state["session_id"]:
            session_status = APIClient.get_session_status(st.session_state["session_id"])
            st.json(session_status)
        else:
            st.write("No active session.")

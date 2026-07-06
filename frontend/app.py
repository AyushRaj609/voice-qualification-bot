import streamlit as st
import requests
import time

# API Configuration
API_URL = "http://localhost:8000/session"

# Page Settings
st.set_page_config(
    page_title="Voice Bot Simulation System",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Session State Initialization
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "current_state" not in st.session_state:
    st.session_state.current_state = "IDLE"
if "current_question" not in st.session_state:
    st.session_state.current_question = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "duration" not in st.session_state:
    st.session_state.duration = 0.0
if "final_result" not in st.session_state:
    st.session_state.final_result = None
if "attempts" not in st.session_state:
    st.session_state.attempts = 0
if "answers" not in st.session_state:
    st.session_state.answers = []

def start_conversation(bot_type: str):
    try:
        res = requests.post(f"{API_URL}/start", json={"bot_type": bot_type})
        if res.status_code == 201:
            data = res.json()
            st.session_state.session_id = data["session_id"]
            st.session_state.current_state = data["current_state"]
            st.session_state.current_question = data["current_question"]
            st.session_state.chat_history = [{"role": "assistant", "text": data["speech_text"]}]
            st.session_state.duration = data["duration"]
            st.session_state.final_result = None
            st.session_state.attempts = 0
            st.session_state.answers = []
            st.toast("Conversation started!", icon="🚀")
        else:
            st.error(f"Failed to start conversation. Server returned: {res.text}")
    except requests.exceptions.ConnectionError:
        st.error("Connection Error: Backend server is not running. Please start it using python run.py")

def stop_conversation():
    if not st.session_state.session_id:
        return
    try:
        res = requests.post(f"{API_URL}/end", json={"session_id": st.session_state.session_id})
        if res.status_code == 200:
            st.session_state.current_state = "END"
            st.session_state.final_result = "Terminated by User"
            st.session_state.chat_history.append({"role": "assistant", "text": "Conversation terminated."})
            st.toast("Conversation stopped.", icon="⏹️")
        else:
            st.error(f"Failed to stop conversation: {res.text}")
    except Exception as e:
        st.error(f"Error: {str(e)}")

def submit_answer(raw_answer: str):
    if not st.session_state.session_id or st.session_state.current_state == "END":
        return
    try:
        st.session_state.chat_history.append({"role": "user", "text": raw_answer})
        res = requests.post(f"{API_URL}/answer", json={
            "session_id": st.session_state.session_id,
            "raw_answer": raw_answer
        })
        if res.status_code == 200:
            data = res.json()
            st.session_state.current_state = data["current_state"]
            st.session_state.current_question = data["current_question"]
            st.session_state.chat_history.append({"role": "assistant", "text": data["speech_text"]})
            st.session_state.duration = data["duration"]
            st.session_state.final_result = data["final_result"]
            st.session_state.attempts = data["attempts"]
            st.session_state.answers = data["answers"]
        else:
            st.error(f"Error submitting answer: {res.text}")
    except Exception as e:
        st.error(f"Error submitting answer: {str(e)}")

# Sidebar Controls
with st.sidebar:
    st.image("https://img.icons8.com/clouds/100/microphone.png", width=80)
    st.title("Bot Settings")
    st.markdown("---")
    
    bot_type_display = st.selectbox(
        "Select Bot",
        options=["Lead Qualifier", "Personal Loan Eligibility"],
        disabled=(st.session_state.session_id is not None and st.session_state.current_state != "END")
    )
    bot_type_map = {
        "Lead Qualifier": "lead_qualifier",
        "Personal Loan Eligibility": "loan_eligibility"
    }
    selected_bot_type = bot_type_map[bot_type_display]

    col1, col2 = st.columns(2)
    with col1:
        if st.button("▶️ Start", use_container_width=True):
            start_conversation(selected_bot_type)
    with col2:
        if st.button("⏹️ Stop", use_container_width=True, disabled=(st.session_state.session_id is None or st.session_state.current_state == "END")):
            stop_conversation()

    st.markdown("---")
    st.title("Session Information")
    
    # State Badge / Indicator
    state = st.session_state.current_state
    if state == "IDLE":
        st.info("State: IDLE")
    elif state == "END":
        st.error("State: ENDED")
    else:
        st.success(f"State: {state}")

    if st.session_state.session_id:
        st.text(f"Session ID: {st.session_state.session_id[:8]}...")
        st.text(f"Attempts: {st.session_state.attempts}/3")
        
        # Format duration beautifully
        dur = st.session_state.duration
        st.text(f"Duration: {dur:.1f} seconds")

# Main Display Area
st.title("🎙️ Voice Bot Qualification & Eligibility System")
st.markdown("A pure Python simulation of high-fidelity qualification state machines.")
st.markdown("---")

if st.session_state.session_id is None:
    # Welcome / Intro Card
    st.info("### Getting Started\n1. Select a bot configuration from the sidebar.\n2. Click the **Start** button to run the conversation workflow.")
    
    # Render details about selected bot
    st.markdown(f"#### Selected Configuration: **{bot_type_display}**")
    if selected_bot_type == "lead_qualifier":
        st.markdown("""
        **Lead Qualifier Bot** asks:
        1. *Do you own your home?*
        2. *Is your renovation budget over $10,000?*
        3. *Are you planning to start within the next three months?*
        
        *Qualification Rule*: Needs `YES` for all three to become a **Hot Lead**.
        """)
    else:
        st.markdown("""
        **Personal Loan Eligibility Bot** asks:
        1. *Are you a salaried employee?*
        2. *Is your monthly in-hand salary above ₹25,000?*
        3. *Do you currently live in a metro city such as Delhi, Mumbai or Bangalore?*
        
        *Qualification Rule*: Needs `YES` for all three to qualify for a follow-up loan callback.
        """)

else:
    # Active Conversation History
    st.markdown("### Conversation Live Feed")
    
    # Container for message history
    history_container = st.container()
    with history_container:
        for msg in st.session_state.chat_history:
            if msg["role"] == "assistant":
                st.chat_message("assistant", avatar="🤖").write(msg["text"])
            else:
                st.chat_message("user", avatar="👤").write(msg["text"])

    # Active Turn Interaction
    if st.session_state.current_state != "END":
        st.markdown("---")
        
        # Display Current Question Prominently
        if st.session_state.current_question:
            st.info(f"👉 **Question:** {st.session_state.current_question}")
        
        # Columns for Quick Actions & Free-Text
        col1, col2 = st.columns([1, 4])
        with col1:
            # Quick Selection Buttons
            q1, q2 = st.columns(2)
            if q1.button("✅ Yes", use_container_width=True):
                submit_answer("YES")
                st.rerun()
            if q2.button("❌ No", use_container_width=True):
                submit_answer("NO")
                st.rerun()
        with col2:
            # Chat text input (runs automatically when submitted)
            user_input = st.chat_input("Type your response here (e.g. 'Yeah', 'No', 'Maybe')...")
            if user_input:
                submit_answer(user_input)
                st.rerun()
    else:
        st.markdown("---")
        st.markdown("### Conversation Summary")
        
        # Final result panel
        res = st.session_state.final_result
        if res in ("Qualified", "Eligible"):
            st.success(f"🎉 **Status:** {res}")
        elif res == "Failed Validation":
            st.error("⚠️ **Status:** Failed Validation (Maximum invalid attempts reached)")
        elif res == "Terminated by User":
            st.warning("⏹️ **Status:** Terminated by User")
        else:
            st.error(f"❌ **Status:** {res}")

        # Summary Metrics
        m1, m2, m3 = st.columns(3)
        m1.metric("Selected Bot", bot_type_display)
        m2.metric("Total Duration", f"{st.session_state.duration:.1f}s")
        m3.metric("State Machine Status", st.session_state.current_state)

        # Answers Expander
        with st.expander("Session Details & Answers"):
            st.write(f"**Session UUID:** {st.session_state.session_id}")
            st.write(f"**Collected Answers:** {st.session_state.answers}")
            st.write(f"**Failed Retries:** {st.session_state.attempts}")

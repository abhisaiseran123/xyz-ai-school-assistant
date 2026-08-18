"""
XYZ AI -- Streamlit frontend.

Sections:
  1. Config & constants
  2. Session state
  3. API helper functions
  4. Styling
  5. Login screen
  6. Main chat screen (persona header, escalation buttons, chat history,
     confirm/cancel buttons, voice input/output, language selector)
"""
import streamlit as st
import streamlit.components.v1 as components
import requests
import json

API_BASE = "https://xyz-ai-school-assistant.onrender.com"

LANGUAGES = [
    "English", "Hindi", "Tamil", "Telugu", "Marathi",
    "Bengali", "Gujarati", "Punjabi", "Kannada", "Malayalam", "Urdu",
]

# Mock users available to "log in" as -- mirrors app/mock_data/school_data.py
MOCK_USERS = [
    {"user_id": "student1", "label": "🎓 Student (Rahul)"},
    {"user_id": "parent1", "label": "👨‍👩‍👧 Parent (Mrs. Sharma)"},
    {"user_id": "teacher1", "label": "🧑‍🏫 Teacher (Mr. Verma)"},
    {"user_id": "principal1", "label": "🏫 Principal (Dr. Iyer)"},
]

st.set_page_config(page_title="XYZ AI", page_icon="🤖", layout="centered")

# ---------------------------------------------------------------------------
# SESSION STATE
# ---------------------------------------------------------------------------
defaults = {
    "session_id": None,
    "user_name": None,
    "user_role": None,
    "messages": [],           # [{role, content}]
    "awaiting_confirmation": False,
    "language": "English",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ---------------------------------------------------------------------------
# API HELPERS
# ---------------------------------------------------------------------------
def api_login(user_id: str) -> dict:
    r = requests.post(f"{API_BASE}/login", json={"user_id": user_id})
    r.raise_for_status()
    return r.json()


def api_chat(session_id: str, message: str, language: str) -> dict:
    r = requests.post(f"{API_BASE}/chat", json={
        "session_id": session_id, "message": message, "language": language,
    })
    r.raise_for_status()
    return r.json()


def send_message(text: str):
    """Sends a message to the backend and updates chat state -- used both
    by typed input and by the escalation/quick-reply buttons, so every
    entry point behaves identically."""
    st.session_state.messages.append({"role": "user", "content": text})
    try:
        data = api_chat(st.session_state.session_id, text, st.session_state.language)
        st.session_state.messages.append({"role": "assistant", "content": data["reply"]})
        st.session_state.awaiting_confirmation = data.get("awaiting_confirmation", False)
    except requests.exceptions.RequestException as e:
        st.session_state.messages.append({"role": "assistant", "content": f"⚠️ Connection error: {e}"})
        st.session_state.awaiting_confirmation = False


# ---------------------------------------------------------------------------
# STYLING
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
* { font-family: 'Inter', sans-serif; }
.stApp { background: #F7F8FB; }
#MainMenu, footer, header { visibility: hidden; }

.avatar-circle {
    width: 64px; height: 64px; border-radius: 50%;
    background: linear-gradient(135deg, #4F46E5, #8B5CF6);
    display: flex; align-items: center; justify-content: center;
    font-size: 28px; margin: 0 auto 8px auto;
    animation: pulse 2.5s ease-in-out infinite;
    box-shadow: 0 6px 18px rgba(99,102,241,0.35);
}
@keyframes pulse {
    0%, 100% { transform: scale(1); }
    50% { transform: scale(1.06); }
}
.role-badge {
    display: inline-block; font-size: 12px; font-weight: 600;
    background: #EEF2FF; color: #4F46E5; padding: 4px 12px;
    border-radius: 20px; margin-bottom: 4px;
}
.stButton > button {
    border-radius: 8px !important; font-weight: 600 !important;
}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# LOGIN SCREEN
# ---------------------------------------------------------------------------
def render_login():
    st.markdown('<div class="avatar-circle">🤖</div>', unsafe_allow_html=True)
    st.markdown("<h2 style='text-align:center;'>XYZ AI</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center; color:#666;'>Your human-like school assistant</p>", unsafe_allow_html=True)
    st.write("")
    st.markdown("**Log in as:**")

    for user in MOCK_USERS:
        if st.button(user["label"], key=f"login_{user['user_id']}", use_container_width=True):
            _do_login(user["user_id"])

    st.write("")
    st.markdown("---")
    st.markdown("**Or log in as any user in the dataset:**")
    st.caption("Try student2-student100, teacher2-teacher20, etc. -- the full mock dataset")
    custom_id = st.text_input("User ID", placeholder="e.g. student47", label_visibility="collapsed")
    if st.button("Log in with this ID", use_container_width=True):
        if custom_id.strip():
            _do_login(custom_id.strip())
        else:
            st.warning("Please type a user ID first.")


def _do_login(user_id: str):
    try:
        data = api_login(user_id)
        st.session_state.session_id = data["session_id"]
        st.session_state.user_name = data["name"]
        st.session_state.user_role = data["role"]
        st.session_state.messages = []
        st.session_state.awaiting_confirmation = False
        st.rerun()
    except requests.exceptions.RequestException as e:
        if e.response is not None and e.response.status_code == 401:
            st.error(f"No user found with ID '{user_id}'. Try something like student1, teacher5, or principal2.")
        else:
            st.error(f"Could not reach backend: {e}")

# ---------------------------------------------------------------------------
# VOICE HELPERS
# ---------------------------------------------------------------------------
def speak_text_js(text: str):
    """Reads text aloud using the browser's built-in speech synthesis --
    no external API needed, purely client-side JS."""
    safe_text = json.dumps(text)
    components.html(f"""
        <script>
            const utter = new SpeechSynthesisUtterance({safe_text});
            window.speechSynthesis.cancel();
            window.speechSynthesis.speak(utter);
        </script>
    """, height=0)


# ---------------------------------------------------------------------------
# MAIN CHAT SCREEN
# ---------------------------------------------------------------------------
def render_chat():
    # --- Header: avatar + role badge + language + logout ---
    top_l, top_r = st.columns([3, 2])
    with top_l:
        st.markdown('<div class="avatar-circle">🤖</div>', unsafe_allow_html=True)
        st.markdown(
            f"<div style='text-align:center;'><span class='role-badge'>{st.session_state.user_role.title()}</span></div>",
            unsafe_allow_html=True,
        )
        st.markdown(f"<h4 style='text-align:center;'>Hi, {st.session_state.user_name} 👋</h4>", unsafe_allow_html=True)
    with top_r:
        st.session_state.language = st.selectbox("🌐 Language", LANGUAGES, index=LANGUAGES.index(st.session_state.language))
        voice_on = st.checkbox("🔊 Read replies aloud", value=False, key="voice_on")
        if st.button("🚪 Log out", use_container_width=True):
            for k in defaults:
                st.session_state[k] = defaults[k]
            st.rerun()

    st.divider()

    # --- Escalation quick-access buttons (per the assessment's example flow) ---
    esc_col1, esc_col2 = st.columns(2)
    with esc_col1:
        if st.button("🧑‍🏫 Talk to Teacher", use_container_width=True):
            send_message("I would like to talk to my teacher.")
            st.rerun()
    with esc_col2:
        if st.button("🏫 Contact School Management", use_container_width=True):
            send_message("I would like to contact school management.")
            st.rerun()

    st.write("")

    # --- Chat history ---
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # Speak the latest assistant reply aloud, if voice is enabled
    if voice_on and st.session_state.messages and st.session_state.messages[-1]["role"] == "assistant":
        speak_text_js(st.session_state.messages[-1]["content"])

    # --- Confirm/Cancel quick buttons, shown only when the AI is waiting
    #     on an explicit escalation confirmation (driven by the backend's
    #     awaiting_confirmation flag -- not guessed from the text) ---
    if st.session_state.awaiting_confirmation:
        st.info("XYZ AI is waiting for your confirmation.")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("✅ Yes, proceed", use_container_width=True):
                send_message("Yes, please proceed.")
                st.rerun()
        with c2:
            if st.button("❌ No, cancel", use_container_width=True):
                send_message("No, cancel that.")
                st.rerun()

    # --- Voice input (browser mic -> Groq Whisper transcription) ---
    audio = st.audio_input("🎤 Or record your question")
    if audio is not None:
        if st.button("Send recording"):
            with st.spinner("Transcribing..."):
                try:
                    transcribe_resp = requests.post(
                        f"{API_BASE}/transcribe",
                        files={"file": ("audio.wav", audio.getvalue(), "audio/wav")},
                    )
                    transcribe_resp.raise_for_status()
                    transcribed_text = transcribe_resp.json()["text"]
                except requests.exceptions.RequestException as e:
                    st.error(f"Transcription failed: {e}")
                    transcribed_text = None

            if transcribed_text:
                send_message(transcribed_text)
                st.rerun()

    # --- Typed chat input ---
    typed = st.chat_input("Type your message...")
    if typed:
        send_message(typed)
        st.rerun()


# ---------------------------------------------------------------------------
# ROUTE: login vs chat screen
# ---------------------------------------------------------------------------
if not st.session_state.session_id:
    render_login()
else:
    render_chat()
import json
import os
import re
from datetime import datetime
from pathlib import Path
import base64

import streamlit as st
from dotenv import load_dotenv

from rag import answer_question
from app.voice_agent import VoiceAgent

try:
    from streamlit_webrtc import WebRtcMode, webrtc_streamer
    from app.continuous_audio import ContinuousAudioProcessor
    CONTINUOUS_AUDIO_AVAILABLE = True
except ImportError:
    CONTINUOUS_AUDIO_AVAILABLE = False

ROOT = Path(__file__).resolve().parent
MEMORY_FILE = ROOT / "memory" / "chat_memory.json"
MEMORY_FILE.parent.mkdir(exist_ok=True)

load_dotenv(ROOT / ".env", override=True)

# Localhost does not need a public STUN lookup. Host candidates avoid ICE delays.
RTC_CONFIGURATION = {"iceServers": []}

# Initialize voice agent
@st.cache_resource
def get_voice_agent():
    """Initialize voice agent once and cache it."""
    return VoiceAgent(model_size="base", device="cpu", compute_type="int8")


def play_audio_auto(audio_bytes):
    """Play audio with autoplay using HTML5 audio tag"""
    if not audio_bytes:
        return
    
    audio_b64 = base64.b64encode(audio_bytes).decode()
    audio_html = f"""
    <audio autoplay>
        <source src="data:audio/wav;base64,{audio_b64}" type="audio/wav">
        Your browser does not support the audio element.
    </audio>
    """
    st.markdown(audio_html, unsafe_allow_html=True)


def load_memory():
    if not MEMORY_FILE.exists():
        return []
    try:
        with MEMORY_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_memory(history):
    with MEMORY_FILE.open("w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def is_call_end_phrase(text):
    """Detect polite phrases that should end the automated conversation."""
    normalized = re.sub(r"[^a-z0-9 ]", " ", (text or "").lower())
    normalized = re.sub(r"\s+", " ", normalized).strip()
    end_phrases = (
        "ok thank you",
        "okay thank you",
        "ok thanks",
        "okay thanks",
        "goodbye",
        "good bye",
        "bye",
        )
    return any(
        normalized == phrase or normalized.endswith(f" {phrase}")
        for phrase in end_phrases
    )


def reset_call_state():
    st.session_state.call_active = False
    st.session_state.call_turn = 0
    st.session_state.call_history = []
    st.session_state.call_started_at = None
    st.session_state.recording_initialized = False


def speak_call_turn(voice_agent, user_text):
    """Create the answer and spoken reply for one conversation turn."""
    if is_call_end_phrase(user_text):
        reply = "Thank you for speaking with TuringEdge. Goodbye."
        return reply, voice_agent.text_to_speech(reply)

    with st.spinner("Searching the TuringEdge catalog..."):
        answer = answer_question(user_text)
    reply = voice_agent.build_phone_call_followup(user_text, answer)
    with st.spinner("🎤 Generating Sarvam voice response..."):
        audio = voice_agent.text_to_speech(reply)
    return reply, audio


def process_call_utterance(voice_agent, audio_bytes, webrtc_ctx=None):
    """Transcribe, answer, speak, and persist one automatically detected utterance."""
    transcribed_text = voice_agent.speech_to_text(audio_bytes)
    if not transcribed_text:
        # Re-enable recording and continue listening
        if webrtc_ctx and webrtc_ctx.audio_processor:
            webrtc_ctx.audio_processor.enable_recording()
        return

    st.session_state.call_turn += 1
    reply, audio_response = speak_call_turn(voice_agent, transcribed_text)
    st.session_state.call_history.extend([
        {"speaker": "Caller", "text": transcribed_text},
        {"speaker": "Agent", "text": reply},
    ])
    st.session_state.history.insert(0, {
        "query": transcribed_text,
        "answer": reply,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "mode": "voice",
    })
    save_memory(st.session_state.history)

    # Disable recording while AI is speaking
    if webrtc_ctx and webrtc_ctx.audio_processor:
        webrtc_ctx.audio_processor.disable_recording()

    if audio_response:
        play_audio_auto(audio_response)
        st.audio(audio_response, format="audio/wav")
    else:
        st.warning("Sarvam could not generate a voice response.")

    # Re-enable recording automatically after AI finishes speaking
    if webrtc_ctx and webrtc_ctx.audio_processor:
        webrtc_ctx.audio_processor.enable_recording()

    if is_call_end_phrase(transcribed_text):
        st.session_state.call_active = False


if "history" not in st.session_state:
    st.session_state.history = load_memory()

if "voice_enabled" not in st.session_state:
    st.session_state.voice_enabled = False

if "call_active" not in st.session_state:
    st.session_state.call_active = False
if "call_turn" not in st.session_state:
    st.session_state.call_turn = 0
if "call_history" not in st.session_state:
    st.session_state.call_history = []
if "call_started_at" not in st.session_state:
    st.session_state.call_started_at = None
if "recording_initialized" not in st.session_state:
    st.session_state.recording_initialized = False

st.set_page_config(page_title="TuringEdge RAG", page_icon="🔎", layout="wide")
st.title("TuringEdge Voice & Search Agent")
st.write("Search the TuringEdge product and service catalog using voice or text with semantic retrieval and AI answer generation.")

# Sidebar: Voice Settings
with st.sidebar:
    st.subheader("⚙️ Voice Settings")
    st.session_state.voice_enabled = st.checkbox("Enable Voice Input & Output", value=False)
    
    if st.session_state.voice_enabled:
        voice_agent = get_voice_agent()
        st.caption(f"Sarvam voice: {voice_agent.sarvam_voice}")
        st.caption(f"Sarvam model: {voice_agent.sarvam_model}")

# Main Interface
tab1, tab2 = st.tabs(["🔍 Text Search", "🎤 Voice Search"])

with tab1:
    st.subheader("Text Search")
    query = st.text_input(
        "Search products or services",
        placeholder="Try: DrMate, AI recruiter, enterprise RAG, list all products",
    )
    
    col1, col2 = st.columns([1, 1])
    with col1:
        run_search = st.button("🔎 Search TuringEdge Catalog", use_container_width=True)
    with col2:
        clear_memory = st.button("🗑️ Clear Memory", use_container_width=True)
    
    if clear_memory:
        st.session_state.history = []
        save_memory(st.session_state.history)
        st.success("Search memory cleared.")
    
    if run_search:
        if not query or not query.strip():
            st.warning("Please enter a search query.")
        else:
            q = query.strip()
            with st.spinner("Searching the TuringEdge catalog..."):
                answer = answer_question(q)
            
            record = {
                "query": q,
                "answer": answer,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "mode": "text"
            }
            st.session_state.history.insert(0, record)
            save_memory(st.session_state.history)
            
            st.success("Search Result:")
            st.markdown(answer)
            
            # Offer voice playback if enabled
            if st.session_state.voice_enabled:
                if st.button("🔊 Read Answer Aloud"):
                    voice_agent = get_voice_agent()
                    with st.spinner("🎤 Generating voice response..."):
                        audio_bytes = voice_agent.text_to_speech(answer)
                    if audio_bytes:
                        st.success("✅ Now speaking your answer...")
                        play_audio_auto(audio_bytes)
                        st.audio(audio_bytes, format="audio/wav")
                    else:
                        st.warning("Could not generate audio.")

with tab2:
    st.subheader("Call Center Console")
    
    if not st.session_state.voice_enabled:
        st.info("Enable voice input in the sidebar settings to use voice search.")
    else:
        voice_agent = get_voice_agent()

        st.markdown(
            """
            <style>
            .call-header {
                background: #102a43;
                color: #f5f7fa;
                padding: 1.1rem 1.25rem;
                border-radius: 8px;
                margin: 0.4rem 0 1rem;
            }
            .call-header h3 { margin: 0 0 0.25rem; color: #ffffff; }
            .call-header p { margin: 0; color: #c9d8e6; }
            .call-log {
                border-left: 3px solid #2f80ed;
                padding-left: 1rem;
                margin: 0.75rem 0 1rem;
            }
            .call-log-user { color: #334e68; margin: 0.55rem 0; }
            .call-log-agent { color: #102a43; margin: 0.55rem 0; }
            </style>
            <div class="call-header">
                <h3>☎ TuringEdge Contact Center</h3>
                <p>AI Product Specialist · Voice queue · Sarvam speech</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        call_status = "CONNECTED" if st.session_state.call_active else "READY"
        status_color = "#16825d" if st.session_state.call_active else "#627d98"
        started_at = st.session_state.call_started_at
        elapsed = "--:--"
        if started_at:
            elapsed_seconds = int((datetime.now() - started_at).total_seconds())
            elapsed = f"{elapsed_seconds // 60:02d}:{elapsed_seconds % 60:02d}"

        status_col, agent_col, timer_col = st.columns(3)
        with status_col:
            st.markdown(f"**Status**  \n<span style='color:{status_color};font-weight:700'>{call_status}</span>", unsafe_allow_html=True)
        with agent_col:
            st.markdown("**Agent**  \nTuringEdge AI")
        with timer_col:
            st.markdown(f"**Call time**  \n{elapsed}")

        st.caption("The AI opens the call, handles each customer turn, and closes when the caller says goodbye.")

        start_call = st.button(
            "▶️ Start Automated Conversation",
            disabled=st.session_state.call_active,
        )
        end_call = st.button(
            "⏹️ End Conversation",
            disabled=not st.session_state.call_active,
        )

        if end_call:
            reset_call_state()
            st.info("Conversation ended.")
            st.rerun()

        if start_call:
            st.session_state.call_active = True
            st.session_state.call_turn = 0
            st.session_state.call_history = []
            st.session_state.call_started_at = datetime.now()
            with st.spinner("🎤 Generating intro call..."):
                audio_response = voice_agent.speak_product_call_intro([
                    "AI Recruiter",
                    "DrMate",
                    "InstaScope",
                    "Collections OS",
                ])
            if audio_response:
                st.success("Connected · TuringEdge AI is opening the call")
                play_audio_auto(audio_response)
                st.audio(audio_response, format="audio/wav")
                st.session_state.call_history.append({
                    "speaker": "AI",
                    "text": voice_agent.build_product_call_intro([
                        "AI Recruiter",
                        "DrMate",
                        "InstaScope",
                        "Collections OS",
                    ]),
                })
            else:
                reset_call_state()
                st.warning("Could not generate the TuringEdge AI caller intro.")

        if st.session_state.call_active:
            st.markdown("#### Live Call")
            if CONTINUOUS_AUDIO_AVAILABLE:
                webrtc_ctx = None
                webrtc_error = None
                
                try:

                    webrtc_ctx = webrtc_streamer(
                        key="turingedge_call",
                        mode=WebRtcMode.SENDONLY,
                        audio_processor_factory=ContinuousAudioProcessor,
                        media_stream_constraints={"audio": True, "video": False},
                        async_processing=True,
                        rtc_configuration=RTC_CONFIGURATION,
                    )
                except Exception as e:
                    webrtc_error = str(e)
                    st.error(f"⚠️ WebRTC connection failed: {webrtc_error}")
                    st.info("Troubleshooting: Check your microphone permissions and ensure port 443 is not blocked. Try refreshing the page.")
                    st.session_state.call_active = False
                    webrtc_ctx = None

                if webrtc_ctx is not None:
                    # Initialize recording state if first time
                    if "recording_initialized" not in st.session_state:
                        st.session_state.recording_initialized = False

                    # Enable recording on first load
                    if not st.session_state.recording_initialized and webrtc_ctx.audio_processor:
                        webrtc_ctx.audio_processor.enable_recording()
                        st.session_state.recording_initialized = True

                    # Display recording status
                    status_placeholder = st.empty()
                    
                    @st.fragment(run_every=0.3)
                    def consume_call_audio():
                        if not st.session_state.call_active or not webrtc_ctx.audio_processor:
                            return
                        
                        # Show recording status
                        recording_active = webrtc_ctx.audio_processor.is_recording_enabled()
                        status_text = "🔴 **RECORDING** - Listening for your voice..." if recording_active else "⏸️ AI is speaking..."
                        status_placeholder.markdown(status_text)
                        
                        utterance = webrtc_ctx.audio_processor.get_utterance()
                        if utterance:
                            process_call_utterance(voice_agent, utterance, webrtc_ctx)
                            st.rerun()

                    consume_call_audio()
                    
                    st.info("Connected · Microphone is listening automatically. Speak after the agent finishes.")
                elif webrtc_error:
                    if st.button("🔄 Retry Connection"):
                        # Clear session state to reset connection
                        st.session_state.call_active = False
                        st.session_state.recording_initialized = False
                        st.rerun()
                    
                    st.markdown("""
                    **WebRTC Connection Troubleshooting:**
                    
                    The WebRTC connection timed out during initialization. This can happen due to:
                    - Slow network or high latency
                    - Browser WebRTC stack initialization
                    - System resource constraints
                    
                    **Solutions to try:**
                    1. **Refresh the page** - Click the refresh button in your browser
                    2. **Disable browser extensions** - Some extensions block WebRTC
                    3. **Check microphone permissions** - Ensure browser has microphone access
                    4. **Use a different browser** - Try Chrome, Edge, or Firefox
                    5. **Close other applications** - Free up system memory
                    6. **Check your internet connection** - Run a speed test
                    """)
            else:
                st.warning("Continuous microphone mode requires the Python 3.13 live environment. Use .venv-live to run this app.")

            if st.session_state.call_history:
                with st.expander("Call transcript", expanded=True):
                    for message in st.session_state.call_history:
                        st.markdown(f"**{message['speaker']}:** {message['text']}")

# Search History
st.subheader("📜 Recent Search History")
if st.session_state.history:
    for i, item in enumerate(st.session_state.history[:15]):
        mode_icon = "🎤" if item.get("mode") == "voice" else "🔍"
        col1, col2 = st.columns([1, 5])
        with col1:
            st.caption(f"{mode_icon} {item['timestamp']}")
        with col2:
            with st.expander(f"Q: {item['query'][:50]}..."):
                st.markdown(f"**Query:** {item['query']}")
                st.markdown(f"**Answer:** {item['answer']}")
else:
    st.info("No searches yet. Your searches will appear here.")

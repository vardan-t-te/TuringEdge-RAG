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

ROOT = Path(__file__).resolve().parent
MEMORY_FILE = ROOT / "memory" / "chat_memory.json"
MEMORY_FILE.parent.mkdir(exist_ok=True)

load_dotenv(ROOT / ".env", override=True)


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

st.set_page_config(page_title="TuringEdge RAG", page_icon="🔎", layout="wide")
st.title("🎤 TuringEdge Voice & Search Agent")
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
    st.subheader("Continuous AI Conversation")
    
    if not st.session_state.voice_enabled:
        st.info("Enable voice input in the sidebar settings to use voice search.")
    else:
        voice_agent = get_voice_agent()

        st.markdown("### 📞 TuringEdge AI Outbound Call")
        st.caption("Start the call, speak after each AI reply, and end by saying goodbye or okay thank you.")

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
            with st.spinner("🎤 Generating intro call..."):
                audio_response = voice_agent.speak_product_call_intro([
                    "AI Recruiter",
                    "DrMate",
                    "InstaScope",
                    "Collections OS",
                ])
            if audio_response:
                st.success("🎙️ **TuringEdge AI is calling you now...**")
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
            st.write("Your turn. Record your message, then the AI will reply and wait for the next turn:")
            audio_input = st.audio_input(
                f"Record turn {st.session_state.call_turn + 1}",
                key=f"call_audio_{st.session_state.call_turn}",
                label_visibility="collapsed",
            )

            if audio_input is not None:
                audio_bytes = audio_input.getbuffer().tobytes()
                transcribed_text = voice_agent.speech_to_text(audio_bytes)

                if transcribed_text:
                    st.session_state.call_turn += 1
                    reply, audio_response = speak_call_turn(voice_agent, transcribed_text)
                    st.session_state.call_history.extend([
                        {"speaker": "You", "text": transcribed_text},
                        {"speaker": "AI", "text": reply},
                    ])

                    st.session_state.history.insert(0, {
                        "query": transcribed_text,
                        "answer": reply,
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "mode": "voice",
                    })
                    save_memory(st.session_state.history)

                    st.success(f"**You:** {transcribed_text}")
                    st.markdown(f"**AI:** {reply}")
                    if audio_response:
                        play_audio_auto(audio_response)
                        st.audio(audio_response, format="audio/wav")
                    else:
                        st.warning("Sarvam could not generate a voice response.")

                    if is_call_end_phrase(transcribed_text):
                        st.session_state.call_active = False
                        st.success("Conversation ended. Thank you for speaking with TuringEdge.")
                    else:
                        st.info("Your turn is next. Record another message to continue.")
                else:
                    st.error("Could not transcribe audio. Please record your message again.")

            if st.session_state.call_history:
                with st.expander("Conversation transcript", expanded=True):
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

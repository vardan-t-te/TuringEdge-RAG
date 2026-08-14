import json
import os
from datetime import datetime
from pathlib import Path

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


if "history" not in st.session_state:
    st.session_state.history = load_memory()

if "voice_enabled" not in st.session_state:
    st.session_state.voice_enabled = False

st.set_page_config(page_title="TuringEdge RAG", page_icon="🔎", layout="wide")
st.title("🎤 TuringEdge Voice & Search Agent")
st.write("Search the TuringEdge product and service catalog using voice or text with semantic retrieval and AI answer generation.")

# Sidebar: Voice Settings
with st.sidebar:
    st.subheader("⚙️ Voice Settings")
    st.session_state.voice_enabled = st.checkbox("Enable Voice Input & Output", value=False)
    
    if st.session_state.voice_enabled:
        voice_agent = get_voice_agent()
        
        col1, col2 = st.sidebar.columns(2)
        with col1:
            st.write("Available Voices:")
            voices = voice_agent.list_voices()
            for i, voice in enumerate(voices):
                st.caption(f"{i}: {voice}")
        
        with col2:
            selected_voice = st.number_input("Select voice", min_value=0, max_value=len(voices)-1, value=0)
            voice_agent.set_voice(selected_voice)
        
        voice_speed = st.slider("Speech Speed", 50, 300, 150, step=10)
        voice_agent.tts_engine.setProperty("rate", voice_speed)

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
                    audio_bytes = voice_agent.text_to_speech(answer)
                    if audio_bytes:
                        st.audio(audio_bytes, format="audio/wav")
                    else:
                        st.warning("Could not generate audio.")

with tab2:
    st.subheader("Voice Search")
    
    if not st.session_state.voice_enabled:
        st.info("Enable voice input in the sidebar settings to use voice search.")
    else:
        voice_agent = get_voice_agent()
        
        st.write("Click the microphone button below to record your question:")
        audio_input = st.audio_input("Record a question about TuringEdge products or services", label_visibility="collapsed")
        
        if audio_input is not None:
            st.write("Processing your voice input...")
            
            # Convert audio to text
            audio_bytes = audio_input.getbuffer().tobytes()
            transcribed_text = voice_agent.speech_to_text(audio_bytes)
            
            if transcribed_text:
                st.success(f"**Transcribed:** {transcribed_text}")
                
                # Get RAG answer
                with st.spinner("Searching the TuringEdge catalog..."):
                    answer = answer_question(transcribed_text)
                
                st.markdown("### Answer:")
                st.markdown(answer)
                
                # Provide voice response
                st.markdown("### Voice Response:")
                audio_response = voice_agent.text_to_speech(answer)
                if audio_response:
                    st.audio(audio_response, format="audio/wav")
                else:
                    st.warning("Could not generate voice response.")
                
                # Save to memory
                record = {
                    "query": transcribed_text,
                    "answer": answer,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "mode": "voice"
                }
                st.session_state.history.insert(0, record)
                save_memory(st.session_state.history)
            else:
                st.error("Could not transcribe audio. Please try again.")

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

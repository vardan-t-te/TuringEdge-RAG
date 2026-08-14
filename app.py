import json
from datetime import datetime
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from rag import answer_question

ROOT = Path(__file__).resolve().parent
MEMORY_FILE = ROOT / "memory" / "chat_memory.json"
MEMORY_FILE.parent.mkdir(exist_ok=True)

load_dotenv(ROOT / ".env", override=True)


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

st.set_page_config(page_title="TuringEdge RAG", page_icon="🔎", layout="wide")
st.title("TuringEdge Product & Service Search")
st.write("Search the TuringEdge product and service catalog using semantic retrieval and Groq AI answer generation.")

query = st.text_input(
    "Search products or services",
    placeholder="Try: DrMate, AI recruiter, enterprise RAG, workflow agent",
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
        }
        st.session_state.history.insert(0, record)
        save_memory(st.session_state.history)

        st.success("Search Result:")
        st.markdown(answer)

st.subheader("Recent Search Memory")
if st.session_state.history:
    for item in st.session_state.history[:10]:
        st.markdown(f"**Q:** {item['query']}")
        st.markdown(f"**A:** {item['answer']}")
        st.caption(item["timestamp"])
        st.markdown("---")
else:
    st.info("No saved searches yet. Your latest searches will appear here.")
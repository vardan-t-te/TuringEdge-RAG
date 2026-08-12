import streamlit as st

from app.rag import answer_question


st.set_page_config(page_title="TuringEdge RAG", page_icon="🔎", layout="wide")

st.title("TuringEdge Product & Service Search")
st.write("Search the curated TuringEdge product and service knowledge base using semantic similarity.")

query = st.text_input(
    "Search products or services",
    placeholder="Try: DrMate, AI recruiter, enterprise RAG, workflow agent",
)

if st.button("Search", use_container_width=True):
    if not query.strip():
        st.warning("Please enter a search term.")
    else:
        with st.spinner("Searching the local knowledge base..."):
            answer = answer_question(query)
            st.success("Most relevant information:")
            st.write(answer)
            st.caption("This result is limited to the matching product or service description from the local catalog.")

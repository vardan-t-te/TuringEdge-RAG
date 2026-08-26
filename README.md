# TuringEdge RAG Agent

This project implements a local, semantic-search retrieval system for TuringEdge products and services.

## Structure
- app/: application package with embeddings, ingestion, retriever, and Streamlit entry points
- data/products/: product descriptions in text files
- data/services/: service descriptions in text files
- vector_store/: saved embeddings for each product/service document
- app.py: project root Streamlit entry point
- .env: model and data-path configuration
- requirements.txt: Python dependencies

## Workflow
1. Read the product and service text files in the data folders.
2. Generate embeddings with sentence-transformers.
3. Store document vectors in the vector_store directory.
4. Search using cosine similarity against the user query.
5. Return only the most relevant product or service description.

## Run
From the project folder:

```powershell
.venv-live\Scripts\Activate.ps1
pip install -r requirements.txt
python -m streamlit run app_voice.py
```

Alternative entry point:

```powershell
python -m streamlit run app.py
```

## Example queries
- DrMate
- AI recruiter
- enterprise RAG
- workflow agent

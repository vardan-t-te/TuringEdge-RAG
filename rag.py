import os
from pathlib import Path

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from app.embeddings import embed_text
from app.ingest import build_document_catalog

ROOT = Path(__file__).resolve().parent.parent
VECTOR_STORE_DIR = ROOT / "vector_store"


def load_vectors():
    docs = build_document_catalog()
    vectors = {}
    for doc in docs:
        path = VECTOR_STORE_DIR / f"{doc['id']}.npy"
        if path.exists():
            vectors[doc["id"]] = np.load(path)
    return docs, vectors


def search(query: str, top_k: int = 3):
    docs, vectors = load_vectors()
    if not docs:
        return []

    if not vectors:
        for doc in docs:
            vector_path = VECTOR_STORE_DIR / f"{doc['id']}.npy"
            vector = embed_text([doc["text"]])[0]
            np.save(vector_path, vector)
            vectors[doc["id"]] = vector

    query_embedding = embed_text([query])[0]
    ranked = []
    for doc in docs:
        vector = vectors.get(doc["id"])
        if vector is None:
            continue
        similarity = cosine_similarity([query_embedding], [vector])[0][0]
        ranked.append({
            "title": doc["title"],
            "category": doc["category"],
            "score": float(similarity),
            "text": doc["text"],
        })

    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked[:top_k]


def answer_question(query: str):
    results = search(query, top_k=3)
    if not results:
        return "I could not find relevant information for your question."

    best = results[0]
    return best["text"]

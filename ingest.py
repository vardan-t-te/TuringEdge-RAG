import os
from pathlib import Path

from app.embeddings import embed_text


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
VECTOR_STORE_DIR = ROOT / "vector_store"
VECTOR_STORE_DIR.mkdir(exist_ok=True)


def build_document_catalog():
    docs = []
    for category in ["products", "services"]:
        folder = DATA_DIR / category
        for path in sorted(folder.glob("*.txt")):
            text = path.read_text(encoding="utf-8")
            docs.append({
                "id": path.stem,
                "category": category,
                "title": path.stem.replace("_", " ").title(),
                "text": text,
                "path": str(path),
            })
    return docs


def build_vector_store():
    docs = build_document_catalog()
    texts = [doc["text"] for doc in docs]
    embeddings = embed_text(texts)

    for doc, embedding in zip(docs, embeddings):
        vector_path = VECTOR_STORE_DIR / f"{doc['id']}.npy"
        import numpy as np
        np.save(vector_path, embedding)

    return docs

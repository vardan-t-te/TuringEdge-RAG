import os
from pathlib import Path

import numpy as np

from app.embeddings import embed_text


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
VECTOR_STORE_DIR = ROOT / "vector_store"
VECTOR_STORE_DIR.mkdir(exist_ok=True)


def build_document_catalog():
    docs = []

    company_path = DATA_DIR / "company.txt"
    if company_path.exists():
        text = company_path.read_text(encoding="utf-8")
        docs.append({
            "id": "company",
            "category": "company",
            "title": "TuringEdge",
            "text": text,
            "path": str(company_path),
        })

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
    for doc in docs:
        vector_path = VECTOR_STORE_DIR / f"{doc['id']}.npy"
        if not vector_path.exists():
            vector = embed_text([doc["text"]])[0]
            np.save(vector_path, vector)
    return docs

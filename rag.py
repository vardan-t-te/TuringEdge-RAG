import os
import re
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from groq import Groq
from sklearn.metrics.pairwise import cosine_similarity

from app.embeddings import embed_text
from ingest import build_document_catalog, build_vector_store

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", override=True)

VECTOR_STORE_DIR = ROOT / "vector_store"
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")


def load_vectors():
    docs = build_document_catalog()
    vectors = {}
    for doc in docs:
        path = VECTOR_STORE_DIR / f"{doc['id']}.npy"
        if path.exists():
            vectors[doc["id"]] = np.load(path)
        else:
            vector = embed_text([doc["text"]])[0]
            np.save(path, vector)
            vectors[doc["id"]] = vector
    return docs, vectors


def _is_company_query(query: str) -> bool:
    text = query.lower().strip()
    company_tokens = [
        "about the company",
        "about turingedge",
        "who is turingedge",
        "what is turingedge",
        "what does turingedge do",
        "tell me about turingedge",
        "company overview",
        "turing edge company",
    ]
    return any(token in text for token in company_tokens)


def _is_product_catalog_query(query: str) -> bool:
    text = query.lower().strip()
    triggers = [
        "product list",
        "products list",
        "all products",
        "list all products",
        "list products",
        "what products",
        "which products",
        "products does turingedge",
        "turingedge products",
        "company products",
        "our products",
        "your products",
        "tell me about products",
        "show products",
        "show me products",
        "products available",
        "available products",
        "product portfolio",
        "products portfolio",
        "what are your products",
        "what are the products",
        "products do you have",
        "products are there",
        "product offering",
        "product offerings",
        "complete products",
        "all product",
    ]
    return any(token in text for token in triggers) or (
        ("product" in text or "products" in text) and any(word in text for word in ["list", "show", "what", "which", "tell", "about", "available", "portfolio", "do you have", "are there", "offering"])
    )


def _keyword_boost(query: str, doc: dict) -> float:
    q = query.lower()
    text = (doc["title"] + " " + doc["text"]).lower()
    boost = 0.0

    if any(token in q for token in ["clinical", "documentation", "doctor", "clinic", "paperwork", "patient", "appointment", "visit"]):
        if "drmate" in text or "clinic operations" in text:
            boost += 2.5

    if any(token in q for token in ["recruit", "hiring", "interview", "candidate", "talent", "screening"]):
        if "ai recruiter" in text or "voice-first" in text:
            boost += 2.2

    if any(token in q for token in ["medimentor", "medi mentor", "medical mentor", "neet", "exam prep", "medical education", "coaching"]):
        if "medimentor" in text or "medical education" in text or "neet pg" in text:
            boost += 3.0

    if any(token in q for token in ["rag", "knowledge", "documents", "enterprise", "copilot"]):
        if "enterprise rag" in text or "knowledge retrieval" in text:
            boost += 2.0

    if any(token in q for token in ["what is turingedge", "who is turingedge", "turingedge company", "company overview", "about turingedge"]):
        if doc["category"] == "company":
            boost += 2.5

    if "turingedge" in q and "solution" in q and ("hospital" in q or "clinical" in q or "documentation" in q):
        if "drmate" in text or "clinic operations" in text:
            boost += 2.0

    return boost


def _canonical_product_match(query: str):
    """Return the canonical product title when the user names a specific product."""
    text = (query or "").lower().strip()
    if not text:
        return None

    product_aliases = {
        "drmate": ["drmate", "dr mate"],
        "ai recruiter": ["ai recruiter", "ai-recruiter", "ai recruiter"],
        "instascope": ["instascope", "insta scope", "insta-scope"],
        "outreach agent": ["outreach agent", "outreach-agent", "outreach"],
        "collections os": ["collections os", "collections-os", "collections"],
        "bandify ielts": ["bandify ielts", "bandify-ielts", "bandify", "ielts"],
        "2bigha": ["2bigha", "2 bigha", "two bigha"],
        "medimentor": ["medimentor", "medi mentor", "medi-mentor", "medical mentor"],
    }

    normalized = text.replace("-", " ").replace("_", " ")
    for canonical, aliases in product_aliases.items():
        for alias in aliases:
            if normalized == alias or alias in normalized:
                return canonical
    return None


def search(query: str, top_k: int = 4):
    build_vector_store()
    docs, vectors = load_vectors()
    if not docs:
        return []

    q = query.lower().strip()
    is_product_query = _is_product_catalog_query(query) or (
        ("product" in q or "products" in q)
        and not any(p.lower() in q for p in ["drmate", "ai recruiter", "instascope", "outreach agent", "collections os", "bandify", "2bigha", "medimentor"])
    )

    if is_product_query:
        docs = [doc for doc in docs if doc["category"] == "products"]
        top_k = len(docs)  # Return ALL products

    query_embedding = embed_text([query])[0]
    ranked = []

    for doc in docs:
        if _is_company_query(query) and doc["category"] != "company":
            continue
        if _is_product_catalog_query(query) and doc["category"] != "products":
            continue
        vector = vectors.get(doc["id"])
        if vector is None:
            continue
        similarity = cosine_similarity([query_embedding], [vector])[0][0]
        score = float(similarity) + _keyword_boost(query, doc)
        ranked.append({
            "title": doc["title"],
            "category": doc["category"],
            "score": score,
            "text": doc["text"],
        })

    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked[:top_k]


def ask_groq(query: str, results: list):
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None

    context = "\n\n".join(
        f"{item['title']}: {item['text']}" for item in results
    )

    prompt_templates = [
        (
            "You are a TuringEdge AI search assistant. Use only the retrieved context below to answer the user's question. "
            "Give a concise, factual answer in plain language. Do not add outside information. "
            "If the retrieved context contains a matching product, service, or company description, answer from that context only.",
            f"Query: {query}\n\nRetrieved context:\n{context}"
        ),
        (
            "You are a grounded search assistant. Answer the question based strictly on the context. "
            "Summarize the most relevant TuringEdge product, service, or company information in 2-5 sentences. "
            "If the context matches the query, say so directly and quote only facts from the context.",
            f"User question: {query}\n\nContext:\n{context}"
        ),
    ]

    try:
        client = Groq(api_key=api_key)
        for system_content, user_content in prompt_templates:
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                temperature=0.2,
                messages=[
                    {"role": "system", "content": system_content},
                    {"role": "user", "content": user_content},
                ],
                max_tokens=500,
            )
            answer = response.choices[0].message.content.strip()
            if answer and "I could not find relevant information" not in answer.lower():
                return answer
        return None
    except Exception:
        return None


def _local_answer_summary(query: str, results: list) -> str:
    """Build a concise AI-style summary when the API is unavailable."""
    if not results:
        return "I could not find relevant information for your question."

    best = results[0]
    title = best.get("title") or "TuringEdge"
    text = best.get("text") or ""
    short_text = re.sub(r"\s+", " ", text).strip()

    if len(short_text) > 350:
        short_text = short_text[:347].rstrip() + "..."

    return (
        f"{title}: {short_text}"
    )


def answer_question(query: str):
    results = search(query, top_k=4)
    if not results:
        return "I could not find relevant information for your question."

    q = (query or "").strip().lower()
    product_match = _canonical_product_match(q)

    if _is_product_catalog_query(q):
        names = [item["title"] for item in results if item["category"] == "products"]
        if len(names) >= 1:
            return "TuringEdge products:\n- " + "\n- ".join(names)

    if product_match:
        exact_results = [item for item in results if item["title"].lower() == product_match or product_match in item["title"].lower()]
        if exact_results:
            exact_best = exact_results[0]
            groq_answer = ask_groq(query, results)
            if groq_answer and "I could not find relevant information" not in groq_answer.lower():
                return groq_answer
            return _local_answer_summary(query, [exact_best])

    product_results = [item for item in results if item["category"] == "products"]
    if product_results and not any(p.lower() in q for p in ["drmate", "ai recruiter", "instascope", "outreach agent", "collections os", "bandify", "2bigha", "medimentor", "medi mentor"]):
        if any(word in q for word in ["product", "products", "portfolio", "catalog", "what do you have", "what do you offer"]):
            names = [item["title"] for item in results if item["category"] == "products"]
            if len(names) >= 1:
                groq_answer = ask_groq(query, results)
                if groq_answer and "I could not find relevant information" not in groq_answer.lower():
                    return groq_answer
                return "TuringEdge products:\n- " + "\n- ".join(names)

    best = results[0]
    best_text = (best.get("title") or "").lower()
    best_text_full = (best.get("text") or "").lower()

    exact_match = (
        q in best_text_full
        or best_text in q
        or product_match is not None
        or (q in ["drmate", "dr mate", "ai recruiter", "turingedge", "medimentor", "medi mentor", "medical mentor"])
    )

    groq_answer = ask_groq(query, results)
    if groq_answer and "I could not find relevant information" not in groq_answer.lower():
        return groq_answer

    if exact_match:
        return _local_answer_summary(query, [best])

    return _local_answer_summary(query, [best])

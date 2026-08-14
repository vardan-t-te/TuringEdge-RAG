import os
import re
from typing import List, Dict, Any

import requests
from bs4 import BeautifulSoup
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from PyPDF2 import PdfReader


DEFAULT_URL = "https://www.turingedge.ai/products"

SITE_BASE_URL = "https://www.turingedge.ai"

SEARCH_URL = DEFAULT_URL


PRODUCT_NAMES = [
    "DrMate",
    "AI Recruiter",
    "InstaScope",
    "Outreach Agent",
    "Collections OS",
    "Bandify IELTS",
    "2Bigha",
    "MediMentor",
]


PRODUCTS_CATALOG = {
    "DrMate": {"category": "Healthcare"},
    "AI Recruiter": {"category": "Talent"},
    "InstaScope": {"category": "Creator Economy"},
    "Outreach Agent": {"category": "B2B Sales"},
    "Collections OS": {"category": "Fintech"},
    "Bandify IELTS": {"category": "EdTech"},
    "2Bigha": {"category": "Real Estate"},
    "MediMentor": {"category": "Medical Education"},
}


SERVICES_CATALOG = {
    "Clinic Automation": {"category": "Healthcare"},
    "Voice-first Interviewing": {"category": "Talent"},
    "AI Content & Creator Analytics": {
        "category": "Creator Economy"
    },
    "Revenue Automation": {"category": "B2B Sales"},
    "Debt Recovery Ops": {"category": "Fintech"},
    "IELTS Coaching Support": {"category": "EdTech"},
    "Property Discovery": {"category": "Real Estate"},
    "Mentorship Automation": {
        "category": "Medical Education"
    },
}


PRODUCT_CATALOG = PRODUCTS_CATALOG
SERVICE_CATALOG = SERVICES_CATALOG

__all__ = [
    "DEFAULT_URL",
    "SITE_BASE_URL",
    "SEARCH_URL",
    "PRODUCT_NAMES",
    "PRODUCTS_CATALOG",
    "SERVICES_CATALOG",
    "PRODUCT_CATALOG",
    "SERVICE_CATALOG",
    "extract_text_from_pdf",
    "fetch_web_text",
    "chunk_text",
    "build_retriever",
    "generate_answer",
    "answer_question_from_web",
    "run_search_chat",
]


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract readable text from a PDF and normalize whitespace."""
    reader = PdfReader(pdf_path)
    pages = [page.extract_text() or "" for page in reader.pages]
    text = "\n".join(pages)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def fetch_web_text(url: str) -> str:
    """Fetch and clean text from a public web page."""
    normalized_url = url.rstrip("/")
    if normalized_url.endswith("/products"):
        page_url = normalized_url
    elif normalized_url == "https://www.turingedge.ai":
        page_url = DEFAULT_URL
    else:
        page_url = normalized_url

    response = requests.get(page_url, timeout=20)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    for script in soup(["script", "style", "noscript"]):
        script.decompose()
    text = soup.get_text("\n")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> List[str]:
    """Split text into overlapping chunks for retrieval."""
    if not text:
        return []
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        if end == len(words):
            break
        start = max(0, end - overlap)
    return chunks


def _best_matching_product(query: str) -> str:
    """
    Return the product that is most relevant to the query.

    Matching strategy:
    1. Exact product-name matching after normalization
    2. Semantic keyword matching using product aliases/use cases
    3. TF-IDF fallback
    """

    if not query:
        return ""

    normalized_query = re.sub(r"\s+", " ", query).strip().lower()
    compact_query = re.sub(r"[^a-z0-9]", "", normalized_query)

    def compact_text(value: str) -> str:
        return re.sub(r"[^a-z0-9]", "", value.lower())

    # =========================================================
    # 1. Exact product-name matching after normalization
    # =========================================================

    for product in PRODUCT_NAMES:
        product_name = product.lower()
        compact_product = compact_text(product)
        if (
            normalized_query in product_name
            or product_name in normalized_query
            or compact_query == compact_product
            or compact_query in compact_product
            or compact_product in compact_query
        ):
            return product

    # =========================================================
    # 2. Product aliases / semantic business keywords
    # =========================================================

    product_keywords = {
        "DrMate": [
            "doctor",
            "doctors",
            "clinic",
            "clinics",
            "hospital",
            "hospitals",
            "healthcare",
            "medical",
            "patient",
            "patients",
            "appointment",
            "appointments",
            "opd",
            "clinical",
            "clinical documentation",
            "medical documentation",
            "soap notes",
            "prescription",
            "doctor paperwork",
            "clinic paperwork",
            "hospital management",
            "dr mate",
            "drmate",
        ],
        "AI Recruiter": [
            "ai recruiter",
            "voice first",
            "voice-first",
            "interview",
            "interviews",
            "hiring",
            "recruitment",
            "talent",
            "candidate",
            "screening",
        ],
        "InstaScope": [
            "instascope",
            "social",
            "creator",
            "analytics",
            "content",
            "performance",
        ],
        "Outreach Agent": [
            "outreach",
            "sales",
            "lead",
            "prospect",
            "b2b",
            "engagement",
        ],
        "Collections OS": [
            "collections",
            "debt",
            "recovery",
            "collections os",
            "credit",
        ],
        "Bandify IELTS": [
            "bandify",
            "ielts",
            "english",
            "speaking",
            "writing",
            "test prep",
        ],
        "2Bigha": [
            "2bigha",
            "property",
            "real estate",
            "land",
            "property discovery",
        ],
        "MediMentor": [
            "medimentor",
            "medical education",
            "neet",
            "medical exam",
            "mentor",
        ],
    }

    keyword_scores = {}

    for product in PRODUCT_NAMES:
        keywords = product_keywords.get(product, [])
        score = 0

        for keyword in keywords:
            if keyword.lower() in normalized_query:
                score += 1

        if score > 0:
            keyword_scores[product] = score

    if keyword_scores:
        return max(keyword_scores, key=keyword_scores.get)


    # =========================================================
    # 3. TF-IDF fallback
    # =========================================================

    vectorizer = TfidfVectorizer(
        stop_words="english"
    )

    matrix = vectorizer.fit_transform(
        PRODUCT_NAMES
    )

    query_vec = vectorizer.transform(
        [normalized_query]
    )

    similarities = cosine_similarity(
        query_vec,
        matrix
    ).flatten()

    if len(similarities) == 0:
        return ""

    best_idx = int(
        similarities.argmax()
    )

    best_score = float(
        similarities[best_idx]
    )

    if best_score <= 0:
        return ""

    return PRODUCT_NAMES[best_idx]

def _extract_product_section(text: str, product: str) -> str:
    """Extract only the requested product's own description, not neighboring product or category text."""
    if not text or not product:
        return ""

    start_idx = text.lower().find(product.lower())
    if start_idx == -1:
        return ""

    section_end = len(text)
    for other_product in PRODUCT_NAMES:
        if other_product == product:
            continue
        other_idx = text.lower().find(other_product.lower(), start_idx + len(product))
        if other_idx != -1 and other_idx < section_end:
            section_end = other_idx

    section = text[start_idx:section_end].strip()
    section = re.sub(r"\s+", " ", section)

    trailing_tokens = [
        "Healthcare", "Talent", "Creator Economy", "B2B Sales", "Fintech",
        "EdTech", "Real Estate", "Medical Education", "AI Recruiter", "InstaScope",
        "Outreach Agent", "Collections OS", "Bandify IELTS", "2Bigha", "MediMentor"
    ]
    for token in trailing_tokens:
        if section.lower().endswith(token.lower()):
            section = section[: -len(token)].rstrip(" .:-")
            break

    sentence_match = re.search(rf"{re.escape(product)}.*?[.!?](?=\s+[A-Z][A-Za-z]|$)", section, flags=re.IGNORECASE)
    if sentence_match:
        section = sentence_match.group(0).strip()

    return section.strip()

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
    ]
    return any(token in text for token in triggers) or (
        ("product" in text or "products" in text) and any(word in text for word in ["list", "show", "what", "which", "tell", "about", "available", "portfolio", "do you have", "are there"])
    )


def extract_product_context(
    query,
    products_catalog,
    embeddings,
    top_k=3,
    min_score=0.20
):
    """
    Semantically retrieve relevant product contexts.

    Returns a list of text contexts.
    """

    if not query or not query.strip():
        return []

    if not products_catalog:
        return []

    product_names = list(products_catalog.keys())

    product_texts = []

    for product_name in product_names:

        product = products_catalog[product_name]

        if isinstance(product, dict):

            parts = [product_name]

            for key, value in product.items():

                parts.append(str(key))

                if isinstance(value, list):
                    parts.extend(
                        str(item)
                        for item in value
                    )
                else:
                    parts.append(str(value))

            text = " ".join(parts)

        else:

            text = (
                f"{product_name} {str(product)}"
            )

        product_texts.append(text)

    query_vector = embeddings.encode(
        query,
        normalize_embeddings=True
    )

    product_vectors = embeddings.encode(
        product_texts,
        normalize_embeddings=True
    )

    scores = product_vectors @ query_vector

    ranked_indices = scores.argsort()[::-1]
 
    selected = []

    for index in ranked_indices:

        score = float(scores[index])

        if score < min_score:
            continue

        product_name = product_names[index]

        product = products_catalog[product_name]

        if isinstance(product, dict):

            context = (
                f"Product: {product_name}\n"
                f"{product}"
            )

        else:

            context = (
                f"Product: {product_name}\n"
                f"{product}"
            )

        selected.append(context)

        if len(selected) >= top_k:
            break

    if not selected and len(ranked_indices) > 0:

        best_index = ranked_indices[0]

        product_name = product_names[best_index]

        product = products_catalog[product_name]

        selected.append(
            f"Product: {product_name}\n{product}"
        )

    return selected

def extract_product_context(text: str, query: str) -> List[str]:
    """
    Find the product most relevant to the user's query
    and return only that product's context.
    """

    if not text or not query:
        return []

    # Find the product that best matches the query
    product_name = _best_matching_product(query)

    if not product_name:
        return []

    # Extract only that product's section
    section = _extract_product_section(
        text,
        product_name
    )

    if not section:
        return []

    return [section]

def build_retriever(chunks: List[str]):
    """Create a lightweight retriever based on TF-IDF cosine similarity with product-focused boosting."""
    if not chunks:
        raise ValueError("At least one chunk is required")

    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform(chunks)

    def retrieve(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        query_vec = vectorizer.transform([query])
        similarities = cosine_similarity(query_vec, matrix).flatten()
        results = []
        for idx, score in enumerate(similarities):
            chunk = chunks[idx]
            lower_chunk = chunk.lower()
            boost = 0.0
            if any(term in lower_chunk for term in ["drmate", "ai recruiter", "instascope", "collections os", "bandify", "2bigha", "medimentor", "outreach agent", "product", "products", "service", "services", "platform", "platforms"]):
                boost += 0.25
            if any(term in lower_chunk for term in ["run a clinic", "interview", "analytics", "recovery", "coaching", "land discovery", "mentor"]):
                boost += 0.15
            if any(term in lower_chunk for term in ["healthcare", "fintech", "edtech", "real estate", "creator economy", "medical education", "talent acquisition", "b2b sales"]):
                boost += 0.1
            adjusted_score = float(score + boost)
            if adjusted_score > 0:
                results.append({"chunk_index": idx, "score": adjusted_score, "text": chunk})

        ranked = sorted(results, key=lambda item: item["score"], reverse=True)
        return ranked[:top_k]

    return retrieve


def generate_answer(query: str, context_chunks: List[str]) -> str:
    """Return only the relevant product/service information for the requested query."""
    if not context_chunks:
        return "I could not find any product or service information matching your search."

    first_chunk = re.sub(r"\s+", " ", context_chunks[0]).strip()
    if any(term in query.lower() for term in ["drmate", "ai recruiter", "instascope", "outreach agent", "collections os", "bandify", "2bigha", "medimentor"]):
        return first_chunk[:2000]

    joined = "\n\n".join(context_chunks[:1])
    joined = re.sub(r"\s+", " ", joined).strip()
    return joined[:2000]


def answer_question_from_web(url: str, query: str) -> str:
    """End-to-end answer generation for a public web page, restricted to the exact matching product/service section."""
    text = fetch_web_text(url)
    product_name = _best_matching_product(query)
    if product_name:
        section = _extract_product_section(text, product_name)
        if section:
            return f"{product_name}: {section[:2000]}"

    chunks = chunk_text(text)
    retriever = build_retriever(chunks)
    matches = retriever(query)
    context = [item["text"] for item in matches]
    return generate_answer(query, context)


def run_search_chat(url: str = DEFAULT_URL) -> None:
    """Start an interactive search loop for the user."""
    print("Turingedge Search RAG Agent")
    print("Type your search query about products or services. Type 'exit' to quit.\n")

    text = fetch_web_text(url)
    chunks = chunk_text(text)
    retriever = build_retriever(chunks)

    while True:
        query = input("Search: ").strip()
        if query.lower() in {"exit", "quit", "q"}:
            print("Goodbye!")
            break
        if not query:
            continue

        if _is_product_catalog_query(query):
            sections = []
            for product in PRODUCT_NAMES:
                section = _extract_product_section(text, product)
                if section:
                    sections.append(f"{product}: {section}")
            if sections:
                print("\nAnswer:\n")
                print("\n\n".join(sections))
                print("\n")
                continue

        matches = retriever(query)
        context = [item["text"] for item in matches]
        print("\nAnswer:\n")
        print(generate_answer(query, context))
        print("\n")


if __name__ == "__main__":
    run_search_chat()

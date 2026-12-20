"""
rag_service.py — Backend Service Layer for the Web UI
-------------------------------------------------------
Single entry point the Gradio pages call into.

Provides:
    answer_question(question)      -> {answer, results}   (RAG chatbot)
    search_cases(query, court, year, top_k) -> [result dicts] (case search)
    summarize_document(pdf_path)   -> summary text          (summarize page)

Loading is lazy and failure-tolerant so the UI still starts when the
FAISS index or heavy dependencies are not present.
"""

import os
import re
import threading

_lock = None
_rag  = None

# Candidate index/metadata locations, in priority order.
INDEX_CANDIDATES = [
    ("dataset/processed/judgment_faiss.index",        "dataset/processed/judgment_faiss_metadata.csv"),
    ("data/judgment_faiss.index",                     "data/judgment_faiss_metadata.csv"),
    ("data set/processed/judgment_faiss.index",       "data set/processed/judgment_faiss_metadata.csv"),
]

METADATA_CSV_CANDIDATES = [csv for _, csv in INDEX_CANDIDATES]


def _find_index_paths():
    """Return (index_file, metadata_file) for the first candidate present on disk."""
    for index_file, metadata_file in INDEX_CANDIDATES:
        if os.path.exists(index_file) and os.path.exists(metadata_file):
            return index_file, metadata_file
    return None, None


def _find_metadata_csv():
    """Return the first metadata CSV present on disk, else None."""
    for csv in METADATA_CSV_CANDIDATES:
        if os.path.exists(csv):
            return csv
    return None


def get_rag():
    """
    Lazily build and cache a RAGPipeline.

    Returns None when no FAISS index is available (heavy deps missing,
    index not built yet) — callers must handle that gracefully.
    """
    global _rag, _lock

    if _rag is not None:
        return _rag

    if _lock is None:
        _lock = threading.Lock()

    with _lock:
        if _rag is not None:
            return _rag

        index_file, metadata_file = _find_index_paths()

        if index_file is None:
            return None

        try:
            from modules.rag_pipeline import RAGPipeline

            _rag = RAGPipeline(index_file=index_file, metadata_file=metadata_file, top_k=3)
            return _rag
        except Exception as exc:
            print(f"[rag_service] Failed to load RAG pipeline: {exc}")
            return None


# ──────────────────────────────────────────────
#  Warm-up (call once at app start for fast first reply)
# ──────────────────────────────────────────────

def warm_up():
    """
    Preload the FAISS index, metadata, embedding model and Gemini client.

    Safe to call more than once and safe to run in a background thread.
    """
    try:
        get_rag()
        import modules.summarization  # loads .env + Gemini client
        print("[rag_service] Warm-up complete — chatbot backend ready.")
        return True
    except Exception as exc:
        print(f"[rag_service] Warm-up failed: {exc}")
        return False


# ──────────────────────────────────────────────
#  Chatbot
# ──────────────────────────────────────────────

def answer_question(question: str) -> dict:
    """
    Answer a legal question using retrieval + Gemini.

    Returns:
        {"answer": str, "results": [dicts]}

    Raises RuntimeError with a helpful message when the index is missing.
    """
    question = (question or "").strip()
    if not question:
        return {"answer": "Please type a legal question.", "results": []}

    rag = get_rag()

    if rag is None:
        return {
            "answer": (
                "The judgment index is not built yet, so I cannot retrieve "
                "citations right now. Run the pipeline from the README "
                "(python main.py → convert_chunks.py → create_judgment_embeddings.py "
                "→ build_judgment_faiss.py), then restart the app."
            ),
            "results": [],
        }

    result = rag.query(question)

    return {
        "answer": result.get("answer", ""),
        "results": result.get("results", []),
    }


# ──────────────────────────────────────────────
#  Case search
# ──────────────────────────────────────────────

def _matches_filters(row: dict, court: str = None, year: str = None) -> bool:
    """Apply optional court/year filters to one result row."""
    if court and court not in (None, "", "All Courts", "All Categories"):
        if court.lower() not in str(row.get("court_name") or "").lower():
            return False

    if year and year not in (None, "", "All Years"):
        if not str(row.get("judgment_date") or "").startswith(str(year)):
            return False

    return True


def search_cases(query: str, court: str = None, year: str = None, top_k: int = 5) -> list:
    """
    Search judgments by keyword, case number, or legal issue.

    Priority: FAISS semantic search. Fallback: keyword scan over the
    metadata CSV. Returns up to top_k result dicts (deduplicated by doc_id),
    honouring the court/year filters where possible.
    """
    query = (query or "").strip()
    if not query:
        return []

    results = []

    rag = get_rag()
    if rag is not None:
        try:
            from modules.embedding import semantic_search

            raw = semantic_search(query, rag.index, rag.metadata, top_k=top_k * 3, search_k=top_k * 10)
            results = [r for r in raw if _matches_filters(r, court, year)][:top_k]
        except Exception as exc:
            print(f"[rag_service] Semantic search failed: {exc}")

    if not results:
        results = _keyword_search(query, court, year, top_k)

    return results


def _keyword_search(query: str, court: str, year: str, top_k: int) -> list:
    """Scan the metadata CSV for query matches (no model required)."""
    csv_file = _find_metadata_csv()
    if csv_file is None:
        return []

    try:
        import pandas as pd

        metadata = pd.read_csv(csv_file, low_memory=False)
    except Exception as exc:
        print(f"[rag_service] Could not read metadata CSV: {exc}")
        return []

    def normalize(value):
        if pd.isna(value):
            return ""
        return re.sub(r"[^a-zA-Z0-9]", "", str(value)).lower()

    search_value = normalize(query)
    if not search_value:
        return []

    case_values = metadata["case_number"].apply(normalize) if "case_number" in metadata else None
    text_column = "chunk_text" if "chunk_text" in metadata.columns else None

    mask = None
    if case_values is not None:
        mask = case_values == search_value

    if text_column is not None:
        text_values = metadata[text_column].apply(normalize)
        text_mask = text_values.str.contains(search_value, regex=False, na=False)
        mask = text_mask if mask is None else (mask | text_mask)

    if mask is None or not bool(mask.any()):
        return []

    matches = metadata[mask].drop_duplicates(subset=["doc_id"] if "doc_id" in metadata.columns else None)

    results = []
    for _, row in matches.head(top_k).iterrows():
        results.append({
            "doc_id"       : row.get("doc_id", ""),
            "case_number"  : row.get("case_number", ""),
            "court_name"   : row.get("court_name", ""),
            "judgment_date": row.get("judgment_date", ""),
            "chunk_text"   : str(row.get("chunk_text", "")),
            "similarity"   : None,
        })

    return [r for r in results if _matches_filters(r, court, year)]


# ──────────────────────────────────────────────
#  Summarize an uploaded judgment
# ──────────────────────────────────────────────

def summarize_document(pdf_path: str,
                       court: str = None,
                       case_number: str = None,
                       judgment_date: str = None,
                       category: str = None) -> str:
    """
    Extract text from an uploaded judgment PDF and summarize it with Gemini.

    The UI-collected case details (court, case number, date, category) are
    passed to the summarizer as authoritative metadata, so the summary names
    the right court even when the judgment text cites other courts.

    Returns the summary text.
    """
    from modules.pdf_utils import pdf_to_text, detect_court
    from modules.summarization import generate_summary
    from modules.court_classifier import predict_court

    text = pdf_to_text(pdf_path)

    # Court priority: user selection > trained Random Forest classifier >
    # letterhead/filename detection. This keeps summaries from defaulting
    # to the Supreme Court for High Court uploads.
    if not court:
        court = predict_court(text)

    if not court:
        court = detect_court(text, str(pdf_path).rsplit("\\", 1)[-1].rsplit("/", 1)[-1])

    meta = {
        "court"         : court,
        "case_number"   : case_number,
        "judgment_date" : judgment_date,
        "category"      : category,
    }

    return generate_summary(text, meta=meta)

"""
chunking.py — Judgment Text Chunking Module
---------------------------------------------
Splits judgment text into overlapping paragraph-level chunks
ready for embedding and RAG retrieval.

Chunk size   : 500 words (default)
Overlap size : 50 words  (default)

Based on: feature/nlp-chunking branch
"""

import re


# ──────────────────────────────────────────────
#  Core chunking logic
# ──────────────────────────────────────────────

def paragraph_chunking(text: str, chunk_size: int = 500) -> list:
    """
    Split text into chunks at paragraph boundaries.
    If a single paragraph is too large, split further at sentence level.
    """
    if not text or not isinstance(text, str):
        return []

    paragraphs    = text.split("\n\n")
    chunks        = []
    current_chunk = ""

    for paragraph in paragraphs:
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        current_words   = len(current_chunk.split())
        paragraph_words = len(paragraph.split())

        if current_words + paragraph_words <= chunk_size:
            current_chunk += paragraph + "\n\n"
        else:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())

            if paragraph_words > chunk_size:
                sub_chunks = _split_large_paragraph(paragraph, chunk_size)
                for sc in sub_chunks[:-1]:
                    chunks.append(sc)
                current_chunk = sub_chunks[-1] + "\n\n" if sub_chunks else ""
            else:
                current_chunk = paragraph + "\n\n"

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


def _split_large_paragraph(paragraph: str, chunk_size: int) -> list:
    """Split an oversized paragraph at sentence boundaries."""
    sentences  = re.split(r'(?<=[.!?])\s+', paragraph)
    sub_chunks = []
    current    = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        if len(current.split()) + len(sentence.split()) <= chunk_size:
            current += sentence + " "
        else:
            if current.strip():
                sub_chunks.append(current.strip())
            current = sentence + " "

    if current.strip():
        sub_chunks.append(current.strip())

    return sub_chunks if sub_chunks else [paragraph]


def add_overlap(chunks: list, overlap_words: int = 50) -> list:
    """
    Prepend the last N words of each chunk to the following chunk
    to preserve context across chunk boundaries.
    """
    if not chunks:
        return []

    overlapped     = []
    previous_words = []

    for chunk in chunks:
        current_words  = chunk.split()
        combined_words = previous_words + current_words
        overlapped.append(" ".join(combined_words))
        previous_words = current_words[-overlap_words:] if overlap_words > 0 else []

    return overlapped


def chunk_judgment(judgment: dict, chunk_size: int = 500, overlap_words: int = 50) -> list:
    """
    Split a single judgment dict into overlapping chunks with metadata attached.

    Input judgment dict expected keys:
        doc_id, judgment_text (or cleaned_text), court, court_name,
        case_number, judgment_date

    Returns list of chunk dicts.
    """
    text = judgment.get("cleaned_text") or judgment.get("judgment_text", "")

    raw_chunks = paragraph_chunking(text, chunk_size)
    overlapped = add_overlap(raw_chunks, overlap_words)

    result = []
    for i, chunk_text in enumerate(overlapped):
        result.append({
            "chunk_id"      : f"{judgment.get('doc_id', 'unknown')}_chunk_{i + 1}",
            "doc_id"        : judgment.get("doc_id", ""),
            "court"         : judgment.get("court", ""),
            "court_name"    : judgment.get("court_name", ""),
            "case_number"   : judgment.get("case_number", ""),
            "judgment_date" : judgment.get("judgment_date", ""),
            "chunk_index"   : i + 1,
            "total_chunks"  : len(overlapped),
            "chunk_text"    : chunk_text,
            "word_count"    : len(chunk_text.split()),
        })

    return result


def chunk_all_judgments(judgments: list, chunk_size: int = 500, overlap_words: int = 50) -> list:
    """Split every judgment in a list into overlapping chunks."""
    all_chunks = []
    for judgment in judgments:
        all_chunks.extend(chunk_judgment(judgment, chunk_size, overlap_words))
    return all_chunks

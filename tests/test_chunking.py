"""
Test: Paragraph Chunking
--------------------------
Judgment text-ai chunks-aa correct-aa convert aagudhaa nu verify pannuvathu.
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from preprocessing.chunking        import paragraph_chunking, chunk_judgment, chunk_all_judgments
from preprocessing.pdf_extraction  import load_extracted_judgments
from preprocessing.text_cleaning   import clean_all_judgments

JSONL_PATH = r"dataset\processed\cleaned_judgments.jsonl"


def test_simple_example():
    """3 paragraphs → atleast 1 chunk."""
    text = (
        "The petitioner filed a case before the Supreme Court.\n\n"
        "The court examined all the evidence and reviewed the arguments carefully.\n\n"
        "The court delivered its final judgment in favour of the petitioner."
    )
    chunks = paragraph_chunking(text, chunk_size=500)
    assert len(chunks) >= 1, "Should produce at least 1 chunk"


def test_chunk_size_limit():
    """Every chunk must be within 600 words (500 + small buffer)."""
    paragraphs = [" ".join([f"word{j}" for j in range(80)]) for _ in range(10)]
    text   = "\n\n".join(paragraphs)
    chunks = paragraph_chunking(text, chunk_size=500)
    for i, chunk in enumerate(chunks, 1):
        wc = len(chunk.split())
        assert wc <= 600, f"Chunk {i} exceeded limit: {wc} words"


def test_large_paragraph():
    """Single paragraph >500 words must be split into 2+ chunks."""
    sentences = [f"This is sentence number {i} in a very long paragraph." for i in range(1, 101)]
    big_para  = " ".join(sentences)
    chunks    = paragraph_chunking(big_para, chunk_size=500)
    assert len(chunks) >= 2, "Large paragraph must be split"


def test_real_judgment():
    """Real judgment chunks must have chunk_id and word_count."""
    judgments = load_extracted_judgments(JSONL_PATH, limit=3)
    cleaned   = clean_all_judgments(judgments)
    for j in cleaned:
        chunks = chunk_judgment(j, chunk_size=500)
        assert len(chunks) >= 1,          f"{j['doc_id']} produced 0 chunks"
        assert "chunk_id"   in chunks[0], "chunk_id missing"
        assert "word_count" in chunks[0], "word_count missing"


def test_chunk_metadata():
    """All 10 required keys must be present in each chunk."""
    judgments = load_extracted_judgments(JSONL_PATH, limit=1)
    cleaned   = clean_all_judgments(judgments)
    chunks    = chunk_judgment(cleaned[0], chunk_size=500)
    required  = [
        "chunk_id", "doc_id", "court", "court_name",
        "case_number", "judgment_date",
        "chunk_index", "total_chunks", "chunk_text", "word_count"
    ]
    for key in required:
        assert key in chunks[0], f"Missing key: '{key}'"


def test_bulk_chunking():
    """100 judgments bulk chunk — total chunks must be > 0."""
    judgments  = load_extracted_judgments(JSONL_PATH, limit=100)
    cleaned    = clean_all_judgments(judgments)
    all_chunks = chunk_all_judgments(cleaned, chunk_size=500)
    assert len(all_chunks) > 0, "Bulk chunking produced no chunks"
    assert all("chunk_id" in c for c in all_chunks), "Some chunks missing chunk_id"

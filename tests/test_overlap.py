"""
Test: Chunk Overlap
---------------------
Overlap correct-aa apply aagudhaa nu verify pannuvathu.
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from preprocessing.chunking        import paragraph_chunking, add_overlap, chunk_judgment, chunk_all_judgments
from preprocessing.pdf_extraction  import load_extracted_judgments
from preprocessing.text_cleaning   import clean_all_judgments

JSONL_PATH = r"dataset\processed\cleaned_judgments.jsonl"


def test_before_after_overlap():
    """Chunk 2 must start with the last 5 words of Chunk 1."""
    chunks = [
        "The court examined the evidence and reviewed the case carefully.",
        "The final judgment was delivered by the bench.",
    ]
    overlapped   = add_overlap(chunks, overlap_words=5)
    chunk1_last5 = " ".join(chunks[0].split()[-5:])
    assert overlapped[1].startswith(chunk1_last5), \
        f"Chunk 2 must start with '{chunk1_last5}', got '{overlapped[1][:50]}'"


def test_first_chunk_no_prefix():
    """First chunk must be unchanged — no overlap prefix."""
    chunks     = ["First chunk content here.", "Second chunk content here."]
    overlapped = add_overlap(chunks, overlap_words=10)
    assert overlapped[0] == chunks[0], "First chunk must not be modified"


def test_overlap_word_count():
    """Second chunk must be exactly 100 + 50 = 150 words."""
    chunk_a    = " ".join([f"w{i}" for i in range(100)])
    chunk_b    = " ".join([f"x{i}" for i in range(100)])
    chunk_c    = " ".join([f"y{i}" for i in range(100)])
    overlapped = add_overlap([chunk_a, chunk_b, chunk_c], overlap_words=50)
    assert len(overlapped[0].split()) == 100, "First chunk: 100 words"
    assert len(overlapped[1].split()) == 150, "Second chunk: 100 + 50 = 150 words"
    assert len(overlapped[2].split()) == 150, "Third chunk: 100 + 50 = 150 words"


def test_real_judgment_overlap():
    """Chunk 2+ must have more words than the raw (non-overlapped) chunk."""
    judgments   = load_extracted_judgments(JSONL_PATH, limit=1)
    cleaned     = clean_all_judgments(judgments)
    j           = cleaned[0]
    text        = j.get("cleaned_text") or j.get("judgment_text", "")
    raw_chunks  = paragraph_chunking(text, chunk_size=500)
    with_overlap = chunk_judgment(j, chunk_size=500, overlap_words=50)
    assert with_overlap[0]["word_count"] == len(raw_chunks[0].split()), \
        "First chunk word count must equal raw"
    for i in range(1, len(raw_chunks)):
        assert with_overlap[i]["word_count"] > len(raw_chunks[i].split()), \
            f"Chunk {i+1} must have overlap words added"


def test_context_continuity():
    """Previous chunk's last 10 words must appear at the start of the next."""
    text = (
        "The petitioner approached the High Court challenging the impugned order. "
        "The court issued notice to the respondents and heard both sides.\n\n"
        "The respondent filed an appeal before the Division Bench. "
        "The Division Bench admitted the appeal and stayed the order."
    )
    raw_chunks = paragraph_chunking(text, chunk_size=30)
    overlapped  = add_overlap(raw_chunks, overlap_words=10)
    for i in range(1, len(raw_chunks)):
        prev_last10 = " ".join(raw_chunks[i - 1].split()[-10:])
        assert prev_last10 in overlapped[i], \
            f"Chunk {i+1} must contain last 10 words of chunk {i}"


def test_overlap_empty_input():
    """Empty list must return empty list."""
    assert add_overlap([], overlap_words=50) == []


def test_bulk_with_overlap():
    """100 judgments with overlap — all chunks must have word_count > 0."""
    judgments  = load_extracted_judgments(JSONL_PATH, limit=100)
    cleaned    = clean_all_judgments(judgments)
    all_chunks = chunk_all_judgments(cleaned, chunk_size=500, overlap_words=50)
    assert len(all_chunks) > 0, "No chunks produced"
    assert all(c["word_count"] > 0 for c in all_chunks), "Some chunks have 0 words"

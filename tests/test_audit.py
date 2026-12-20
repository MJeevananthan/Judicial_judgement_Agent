"""
Audit Tests — covers every gap found in the code audit.

Bug refs:
  Bug 1 : clean_text strips en/em dashes and curly quotes
  Bug 2 : clean_text destroys Tamil script
  Bug 3 : import fitz deprecated (import-time check)
  Bug 4 : load_extracted_judgments(limit=0) returned all records
  Bug 5 : tag_all_chunks silently orphaned chunks with unknown doc_id
  Bug 6 : main.py wrote "text", chunking.py uses "chunk_text"
  Gap A : no test for limit=0
  Gap B : no test for tag_all_chunks with missing doc_id
  Gap C : no test for chunk_text key in main.py output
  Gap D : show_judgment_summary imported but never called in tests
  Gap E : post-overlap chunks word-count upper bound
  Gap F : invalid JSONL line handling
"""

import os
import sys
import json
import warnings
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from preprocessing.pdf_extraction import load_extracted_judgments
from preprocessing.text_cleaning  import clean_text
from preprocessing.chunking       import add_overlap, paragraph_chunking
from preprocessing.metadata       import tag_all_chunks, build_judgments_map, create_metadata
from preprocessing.chunking       import chunk_all_judgments
from preprocessing.text_cleaning  import clean_all_judgments

JSONL_PATH = r"dataset\processed\cleaned_judgments.jsonl"


# ── Bug 1: en-dash / em-dash / curly quotes preserved ────────────────

def test_en_dash_preserved():
    """En-dash in legal citations must survive cleaning."""
    text   = "AIR 2019\u2013SC\u20134521"   # en-dash
    result = clean_text(text)
    assert "\u2013" in result, "En-dash must be preserved in legal citations"


def test_em_dash_preserved():
    """Em-dash used in judgments must survive cleaning."""
    text   = "The petitioner\u2014being aggrieved\u2014filed an appeal."
    result = clean_text(text)
    assert "\u2014" in result, "Em-dash must be preserved"


def test_curly_quotes_preserved():
    """Curly quotes in quoted orders must survive cleaning."""
    text   = "\u201cThe order is set aside.\u201d"
    result = clean_text(text)
    assert "\u201c" in result or '"' in result, "Curly open-quote must survive"
    assert "\u201d" in result or '"' in result, "Curly close-quote must survive"


# ── Bug 2: Tamil script preserved ────────────────────────────────────

def test_tamil_script_preserved():
    """Tamil characters must not be stripped by clean_text."""
    text   = "இந்த வழக்கு உச்ச நீதிமன்றத்தில் தாக்கல் செய்யப்பட்டது."
    result = clean_text(text)
    # At minimum the Tamil letters must survive (not all become spaces)
    non_space = [c for c in result if c not in (' ', '\n')]
    assert len(non_space) > 5, \
        f"Tamil text destroyed by clean_text. Got: {repr(result[:60])}"


# ── Bug 3: pymupdf import (not fitz deprecated alias) ────────────────

def test_pdf_extraction_uses_pymupdf():
    """pdf_extraction.py must import pymupdf, not the deprecated fitz shim."""
    import preprocessing.pdf_extraction as mod
    import inspect
    source = inspect.getsource(mod)
    assert "import pymupdf" in source, \
        "pdf_extraction.py must use 'import pymupdf as fitz', not 'import fitz'"


# ── Bug 4: limit=0 must load 0 records, not all 5000 ─────────────────

def test_limit_zero_returns_empty():
    """load_extracted_judgments(limit=0) must return an empty list."""
    result = load_extracted_judgments(JSONL_PATH, limit=0)
    assert result == [], f"limit=0 must return [], got {len(result)} records"


def test_limit_none_returns_all():
    """limit=None must return all records."""
    result = load_extracted_judgments(JSONL_PATH, limit=None)
    assert len(result) == 5000, f"limit=None must return 5000, got {len(result)}"


def test_limit_positive_returns_exact():
    """limit=10 must return exactly 10 records."""
    result = load_extracted_judgments(JSONL_PATH, limit=10)
    assert len(result) == 10, f"limit=10 must return 10, got {len(result)}"


# ── Bug 4 cont: invalid JSONL line skipped with warning ──────────────

def test_invalid_jsonl_skipped(tmp_path):
    """Invalid JSON lines must be skipped with a warning, not crash."""
    bad_jsonl = tmp_path / "bad.jsonl"
    bad_jsonl.write_text(
        '{"doc_id": "DOC001", "judgment_text": "valid line"}\n'
        'THIS IS NOT JSON\n'
        '{"doc_id": "DOC002", "judgment_text": "another valid"}\n',
        encoding="utf-8"
    )
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = load_extracted_judgments(str(bad_jsonl))

    assert len(result) == 2, f"Should load 2 valid records, got {len(result)}"
    assert any("invalid JSON" in str(w.message) for w in caught), \
        "Must emit a warning for the invalid line"


# ── Bug 5: tag_all_chunks with unknown doc_id warns, not silently orphan ──

def test_tag_all_chunks_unknown_docid_warns():
    """tag_all_chunks must emit UserWarning when doc_id is not in map."""
    chunks = [{
        "chunk_id"   : "UNKNOWN_chunk_1",
        "doc_id"     : "NONEXISTENT_DOC",
        "chunk_index": 1,
        "total_chunks": 1,
        "word_count" : 50,
        "chunk_text" : "Some text here.",
        "court"      : "",
        "court_name" : "",
        "case_number": "",
        "judgment_date": "",
    }]
    jmap = {}   # empty — doc_id will not be found

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        tagged = tag_all_chunks(chunks, jmap)

    assert len(tagged) == 1, "Chunk must still be tagged (not dropped)"
    assert any(issubclass(w.category, UserWarning) for w in caught), \
        "UserWarning must be raised for unknown doc_id"


def test_tag_all_chunks_known_docid_no_warn():
    """tag_all_chunks must not warn when doc_id is in the map."""
    document = {
        "doc_id"     : "DOC001",
        "court"      : "Madras",
        "court_name" : "Madras High Court",
        "case_number": "W.P.No.1 of 2024",
        "judgment_date": "2024-01-01",
        "language"   : "en",
        "pages"      : 5,
    }
    chunks = [{
        "chunk_id"    : "DOC001_chunk_1",
        "doc_id"      : "DOC001",
        "chunk_index" : 1,
        "total_chunks": 1,
        "word_count"  : 50,
        "chunk_text"  : "Some text here.",
        "court"       : "Madras",
        "court_name"  : "Madras High Court",
        "case_number" : "W.P.No.1 of 2024",
        "judgment_date": "2024-01-01",
    }]
    jmap = build_judgments_map([document])

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        tagged = tag_all_chunks(chunks, jmap)

    user_warnings = [w for w in caught if issubclass(w.category, UserWarning)]
    assert user_warnings == [], f"No UserWarning expected, got: {user_warnings}"
    assert tagged[0]["metadata"]["document_id"] == "DOC001"


# ── Bug 6: main.py output uses "chunk_text" key ──────────────────────

def test_main_output_uses_chunk_text_key():
    """processed_chunks.json must use 'chunk_text' key, not 'text'."""
    output_path = r"output\processed_chunks.json"
    if not os.path.exists(output_path):
        pytest.skip("Run main.py first to generate output")

    with open(output_path, encoding="utf-8") as f:
        data = json.load(f)

    first_chunk = data[0]["chunks"][0]
    assert "chunk_text" in first_chunk, \
        f"Output must use 'chunk_text' key. Keys found: {list(first_chunk.keys())}"
    assert "text" not in first_chunk, \
        "Old 'text' key must not be present — use 'chunk_text'"


# ── Gap D: show_judgment_summary is callable ─────────────────────────

def test_show_judgment_summary_callable():
    """show_judgment_summary must run without error on a real record."""
    from preprocessing.pdf_extraction import show_judgment_summary
    j = load_extracted_judgments(JSONL_PATH, limit=1)[0]
    try:
        show_judgment_summary(j)   # just must not raise
    except Exception as e:
        pytest.fail(f"show_judgment_summary raised: {e}")


# ── Gap E: post-overlap chunk word count upper bound ─────────────────

def test_post_overlap_word_count_upper_bound():
    """After overlap, no chunk should exceed chunk_size + overlap_words + 10 buffer."""
    judgments   = load_extracted_judgments(JSONL_PATH, limit=10)
    cleaned     = clean_all_judgments(judgments)
    all_chunks  = chunk_all_judgments(cleaned, chunk_size=500, overlap_words=50)
    upper_bound = 500 + 50 + 10   # 560
    oversized   = [c for c in all_chunks if c["word_count"] > upper_bound]
    assert oversized == [], \
        f"{len(oversized)} chunks exceed {upper_bound} words. " \
        f"Max found: {max(c['word_count'] for c in all_chunks)}"


# ── Duplicate doc_id detection ────────────────────────────────────────

def test_no_duplicate_chunk_ids_per_document():
    """Within each document, all chunk_ids must be unique."""
    output_path = r"output\processed_chunks.json"
    if not os.path.exists(output_path):
        pytest.skip("Run main.py first to generate output")

    with open(output_path, encoding="utf-8") as f:
        data = json.load(f)

    for doc in data[:50]:   # check first 50 documents
        ids = [c["chunk_id"] for c in doc["chunks"]]
        assert len(ids) == len(set(ids)), \
            f"Duplicate chunk_ids in {doc['document_id']}: {ids}"


# ── No empty chunks ───────────────────────────────────────────────────

def test_no_empty_chunks_in_output():
    """No chunk in processed_chunks.json should have empty chunk_text."""
    output_path = r"output\processed_chunks.json"
    if not os.path.exists(output_path):
        pytest.skip("Run main.py first to generate output")

    with open(output_path, encoding="utf-8") as f:
        data = json.load(f)

    empty = [
        c["chunk_id"]
        for doc in data
        for c in doc["chunks"]
        if not c.get("chunk_text", "").strip()
    ]
    assert empty == [], f"{len(empty)} empty chunks found: {empty[:5]}"

"""
Test: Metadata Tagging
------------------------
Every chunk-kum metadata correct-aa attach aagudhaa nu verify pannuvathu.
"""

import os
import sys
import json
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from preprocessing.metadata       import create_metadata, attach_metadata_to_chunks, tag_all_chunks, build_judgments_map
from preprocessing.chunking       import chunk_judgment, chunk_all_judgments
from preprocessing.pdf_extraction import load_extracted_judgments
from preprocessing.text_cleaning  import clean_all_judgments

JSONL_PATH = r"dataset\processed\cleaned_judgments.jsonl"


def test_create_metadata_basic():
    """10 required metadata fields must be present."""
    document = {
        "doc_id"       : "JUD001",
        "case_title"   : "Ravi vs State",
        "case_number"  : "W.P.No.1234 of 2024",
        "court"        : "Madras",
        "court_name"   : "Madras High Court",
        "pdf_filename" : "judgment_01.pdf",
        "judgment_date": "2024-05-10",
        "language"     : "en",
        "pages"        : 12,
    }
    meta = create_metadata(document, "JUD001_chunk_1", 1, 5, 487)
    required = [
        "document_id", "case_name", "court", "court_name",
        "source", "judgment_date", "chunk_id",
        "chunk_index", "total_chunks", "word_count"
    ]
    for field in required:
        assert field in meta, f"Missing metadata field: '{field}'"


def test_no_none_values():
    """None values must not appear in metadata output."""
    document = {
        "doc_id"     : "JUD002",
        "case_number": "CRL.A.No.100 of 2023",
        "court"      : "Delhi",
        "court_name" : "Delhi High Court",
        "language"   : "en",
        "pages"      : 8,
    }
    meta        = create_metadata(document, "JUD002_chunk_1", 1, 3, 400)
    none_fields = [k for k, v in meta.items() if v is None]
    assert none_fields == [], f"None values found: {none_fields}"


def test_attach_metadata_to_chunks():
    """Every chunk must have metadata with correct document_id and court."""
    judgments = load_extracted_judgments(JSONL_PATH, limit=1)
    cleaned   = clean_all_judgments(judgments)
    j         = cleaned[0]
    chunks    = chunk_judgment(j, chunk_size=500, overlap_words=50)
    tagged    = attach_metadata_to_chunks(chunks, j)
    for chunk in tagged:
        assert "metadata" in chunk,                                     "metadata field missing"
        assert chunk["metadata"]["document_id"] == j["doc_id"],        "document_id mismatch"
        assert chunk["metadata"]["court"]        == j["court"],         "court mismatch"


def test_before_after_metadata():
    """'metadata' key must be added after tagging."""
    judgments = load_extracted_judgments(JSONL_PATH, limit=1)
    cleaned   = clean_all_judgments(judgments)
    chunks    = chunk_judgment(cleaned[0], chunk_size=500, overlap_words=50)
    tagged    = attach_metadata_to_chunks(chunks, cleaned[0])
    assert "metadata" not in chunks[0], "Original chunk should not have metadata"
    assert "metadata" in tagged[0],     "Tagged chunk must have metadata"


def test_json_serializable():
    """All tagged chunks must be JSON serializable."""
    judgments = load_extracted_judgments(JSONL_PATH, limit=2)
    cleaned   = clean_all_judgments(judgments)
    chunks    = chunk_all_judgments(cleaned, chunk_size=500, overlap_words=50)
    jmap      = build_judgments_map(cleaned)
    tagged    = tag_all_chunks(chunks, jmap)
    for chunk in tagged[:10]:
        try:
            json.dumps(chunk)
        except (TypeError, ValueError) as e:
            pytest.fail(f"{chunk['chunk_id']} not JSON serializable: {e}")


def test_bulk_metadata_tagging():
    """100 judgments bulk tag — all chunks must have metadata."""
    judgments  = load_extracted_judgments(JSONL_PATH, limit=100)
    cleaned    = clean_all_judgments(judgments)
    all_chunks = chunk_all_judgments(cleaned, chunk_size=500, overlap_words=50)
    jmap       = build_judgments_map(cleaned)
    tagged     = tag_all_chunks(all_chunks, jmap)
    missing    = [c for c in tagged if "metadata" not in c]
    assert len(missing) == 0, f"{len(missing)} chunks missing metadata"

"""
Test: PDF/JSONL Extraction
----------------------------
Data load aagudhaa, text irukkaadha, metadata fields irukkaadha nu verify pannuvathu.
"""

import os
import sys
from collections import Counter

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from preprocessing.pdf_extraction import load_extracted_judgments, show_judgment_summary

JSONL_PATH = r"dataset\processed\cleaned_judgments.jsonl"


# ── Fixtures ──────────────────────────────────

@pytest.fixture(scope="module")
def judgments():
    """5 judgments load pannuvathu — all tests share pannurom."""
    return load_extracted_judgments(JSONL_PATH, limit=5)


@pytest.fixture(scope="module")
def judgments_all():
    """All 5000 judgments — court distribution test-ku."""
    return load_extracted_judgments(JSONL_PATH)


# ── Tests ─────────────────────────────────────

def test_load_data():
    """Data load aagudhaa nu check pannum."""
    data = load_extracted_judgments(JSONL_PATH, limit=5)
    assert len(data) == 5, "Should load exactly 5 judgments"


def test_text_extraction(judgments):
    """judgment_text field irukkaadha, 100+ chars irukkaadha nu check pannum."""
    for j in judgments:
        text = j.get("judgment_text", "")
        assert text and len(text) > 100, \
            f"{j.get('doc_id')} — text missing or too short"


def test_metadata_fields(judgments):
    """Required fields — doc_id, court, court_name, judgment_text — present-aa nu check pannum."""
    required = ["doc_id", "court", "court_name", "judgment_text"]
    for j in judgments:
        for field in required:
            assert field in j and j[field], \
                f"{j.get('doc_id')} — missing field: '{field}'"


def test_court_distribution(judgments_all):
    """6 courts present-aa, counts non-zero-aa nu check pannum."""
    expected_courts = {"Madras", "Delhi", "Bombay", "Karnataka", "Kerala", "SupremeCourt"}
    actual_courts   = set(j.get("court") for j in judgments_all)
    assert expected_courts == actual_courts, \
        f"Court mismatch. Got: {actual_courts}"

    counts = Counter(j.get("court") for j in judgments_all)
    for court, count in counts.items():
        assert count > 0, f"{court} has 0 records"


def test_sample_judgment(judgments):
    """First judgment-oda doc_id, court, text — valid-aa nu check pannum."""
    j = judgments[0]
    assert j.get("doc_id"),          "doc_id must not be empty"
    assert j.get("court"),           "court must not be empty"
    assert j.get("judgment_text"),   "judgment_text must not be empty"
    assert j.get("judgment_date"),   "judgment_date must not be empty"

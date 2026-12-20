"""
Test: Text Cleaning
---------------------
Raw text clean aagudhaa, legal terms preserved-aa nu verify pannuvathu.
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from preprocessing.text_cleaning  import clean_text, clean_judgment, clean_all_judgments
from preprocessing.pdf_extraction import load_extracted_judgments

JSONL_PATH = r"dataset\processed\cleaned_judgments.jsonl"


def test_before_after():
    """Extra spaces and blank lines must be removed."""
    text   = "THE   COURT\n\n\n\n  The petitioner   filed\nthe case !!!"
    result = clean_text(text)
    assert "  "    not in result, "Double spaces must be removed"
    assert "\n\n\n" not in result, "Triple newlines must be reduced"


def test_legal_terms_preserved():
    """Section numbers, case numbers, amounts must survive cleaning."""
    text   = "Section 138 of N.I. Act. W.P.No.29162/2025. Rs.50,000/-. IPC 302."
    result = clean_text(text)
    for term in ["138", "29162", "2025", "50,000", "302"]:
        assert term in result, f"Legal term '{term}' must be preserved"


def test_real_judgment_cleaning():
    """Real judgment: cleaned_text must exist and double spaces must be gone."""
    judgments = load_extracted_judgments(JSONL_PATH, limit=3)
    for j in judgments:
        result = clean_judgment(j)
        assert "cleaned_text"       in result, "cleaned_text field missing"
        assert "cleaned_char_count" in result, "cleaned_char_count missing"
        assert "  " not in result["cleaned_text"], \
            f"{j['doc_id']} still has double spaces"


def test_bulk_cleaning():
    """100 judgments bulk clean — all must have cleaned_text."""
    judgments = load_extracted_judgments(JSONL_PATH, limit=100)
    cleaned   = clean_all_judgments(judgments)
    assert len(cleaned) == 100, "Expected 100 cleaned records"
    assert all("cleaned_text" in j for j in cleaned), "Some records missing cleaned_text"

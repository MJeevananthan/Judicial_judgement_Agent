"""
PDF Text Extraction
--------------------
Extracts text from court judgment PDFs using PyMuPDF.
Also loads pre-extracted judgments from JSONL dataset files.
"""

import pymupdf as fitz
import os
import json
import warnings


def extract_text_from_pdf(pdf_path: str) -> list[dict]:
    """
    Extract text from a PDF file, page by page.

    Returns:
        List of dicts: [{"page_number": int, "text": str}, ...]
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    pages = []
    with fitz.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text")
            pages.append({
                "page_number": page_number,
                "text": text.strip()
            })
    return pages


def extract_full_text(pdf_path: str) -> str:
    """
    Extract all pages from a PDF and return as a single string.
    """
    pages = extract_text_from_pdf(pdf_path)
    return "\n\n".join(p["text"] for p in pages if p["text"])


def get_pdf_metadata(pdf_path: str) -> dict:
    """
    Return metadata from a PDF file (title, author, page count).
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    with fitz.open(pdf_path) as document:
        meta       = document.metadata
        page_count = document.page_count

    return {
        "pdf_path"  : pdf_path,
        "page_count": page_count,
        "title"     : meta.get("title", ""),
        "author"    : meta.get("author", ""),
        "subject"   : meta.get("subject", ""),
        "creator"   : meta.get("creator", ""),
    }


# ─────────────────────────────────────────────
#  JSONL dataset loading
# ─────────────────────────────────────────────

CLEANED_JSONL = r"dataset\processed\cleaned_judgments.jsonl"


def load_extracted_judgments(jsonl_path: str = CLEANED_JSONL,
                             limit: int = None) -> list[dict]:
    """
    Load pre-extracted judgments from a JSONL file, one line at a time.

    Args:
        jsonl_path: Path to cleaned_judgments.jsonl
        limit     : Load only the first N records. None loads all records.
                    Passing 0 returns an empty list.

    Returns:
        List of judgment dicts
    """
    judgments = []
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if limit is not None and i >= limit:
                break
            line = line.strip()
            if line:
                try:
                    judgments.append(json.loads(line))
                except json.JSONDecodeError as e:
                    warnings.warn(f"Skipping invalid JSON at line {i+1}: {e}")
    return judgments


def show_judgment_summary(judgment: dict) -> None:
    """Print a short summary of a single judgment record."""
    print(f"Doc ID      : {judgment.get('doc_id', 'N/A')}")
    print(f"Court       : {judgment.get('court_name', 'N/A')}")
    print(f"Case Number : {judgment.get('case_number', 'N/A')}")
    print(f"Date        : {judgment.get('judgment_date', 'N/A')}")
    print(f"Pages       : {judgment.get('pages', 'N/A')}")
    print(f"Char Count  : {judgment.get('char_count', 'N/A')}")
    text = judgment.get("judgment_text", "")
    print(f"Text Preview: {text[:200]}..." if len(text) > 200 else f"Text: {text}")


# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("  pdf_extraction.py — DEMO RUN")
    print("=" * 55)

    print("\n[1] Loading 5 judgments from JSONL...")
    data = load_extracted_judgments(CLEANED_JSONL, limit=5)
    print(f"    Loaded : {len(data)} records")

    print("\n[2] Fields in each record:")
    print("   ", list(data[0].keys()))

    print("\n[3] Summary of first 3 judgments:")
    for i, j in enumerate(data[:3], 1):
        print(f"\n  --- Judgment {i} ---")
        show_judgment_summary(j)

    print("\n[4] limit=0 test — should return 0 records:")
    empty = load_extracted_judgments(CLEANED_JSONL, limit=0)
    print(f"    Result : {len(empty)} records  {'OK' if len(empty) == 0 else 'FAIL'}")

    print("\n[5] Text length distribution (5 judgments):")
    for j in data:
        text = j.get("judgment_text", "")
        print(f"    {j['doc_id'][-35:]:<35} | {len(text):>7,} chars | {len(text.split()):>5} words")

    print("\n" + "=" * 55)
    print("  pdf_extraction.py — DONE")
    print("=" * 55)

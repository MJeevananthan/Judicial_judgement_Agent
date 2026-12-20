"""
Text Cleaning
--------------
Removes unnecessary whitespace, special characters, and blank lines
from raw judgment text.

Important: Legal symbols, case numbers, section numbers, citations,
and Unicode scripts (Tamil, Devanagari) are preserved.
"""

import re


def clean_text(text: str) -> str:
    """
    Clean raw judgment text.

    Steps:
    1. Remove characters outside the legal-safe allowlist.
    2. Collapse extra spaces and tabs to a single space.
    3. Reduce three or more consecutive blank lines to one.
    4. Strip leading and trailing whitespace from each line.
    5. Strip overall leading and trailing whitespace.

    Args:
        text: Raw judgment text string.

    Returns:
        Cleaned text string.
    """
    if not text or not isinstance(text, str):
        return ""

    # Step 1: Keep only legal-safe characters.
    # Allowlist includes letters, digits, common punctuation, legal symbols,
    # en-dash, em-dash, curly quotes, and Unicode scripts (Tamil, Devanagari).
    text = re.sub(
        r'[^\w\s.,;:!?()/\-&%@#"\'\[\]=+*~\n'
        r'\u2013\u2014\u2018\u2019\u201c\u201d'   # en-dash, em-dash, curly quotes
        r'\u0300-\u036f\u0900-\u097f'              # combining marks, Devanagari
        r'\u0b80-\u0bff'                           # Tamil
        r']',
        ' ',
        text
    )

    # Step 2: Collapse multiple spaces and tabs into one space.
    text = re.sub(r'[ \t]+', ' ', text)

    # Step 3: Reduce three or more blank lines to a single blank line.
    text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)

    # Step 4: Strip leading and trailing spaces from each line.
    lines = [line.strip() for line in text.split('\n')]
    text  = '\n'.join(lines)

    # Step 5: Strip overall leading and trailing whitespace.
    return text.strip()


def clean_judgment(judgment: dict) -> dict:
    """
    Clean the text of a single judgment record.
    Does not modify the original dict — returns a new copy.

    Args:
        judgment: Raw judgment dict loaded from JSONL.

    Returns:
        New dict with 'cleaned_text', 'cleaned_char_count',
        and 'chars_removed' fields added.
    """
    raw_text = judgment.get("judgment_text", "")
    cleaned  = clean_text(raw_text)

    result = judgment.copy()
    result["cleaned_text"]        = cleaned
    result["cleaned_char_count"]  = len(cleaned)
    result["chars_removed"]       = len(raw_text) - len(cleaned)
    return result


def clean_all_judgments(judgments: list[dict]) -> list[dict]:
    """
    Clean the text of every judgment in a list.

    Args:
        judgments: List of raw judgment dicts.

    Returns:
        List of cleaned judgment dicts.
    """
    return [clean_judgment(j) for j in judgments]


# ─────────────────────────────────────────────
if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from preprocessing.pdf_extraction import load_extracted_judgments

    print("=" * 55)
    print("  text_cleaning.py — DEMO RUN")
    print("=" * 55)

    print("\n[1] Basic cleaning — extra spaces and blank lines:")
    samples = [
        ("Extra spaces",   "THE   COURT\n\n\n\nThe petitioner   filed\nthe case !!!"),
        ("Legal citation", "Section  138  of  N.I.  Act,   1881   applies."),
        ("Case number",    "W.P.No.  29162   of   2025   before   this   court."),
        ("Blank lines",    "Line one.\n\n\n\n\nLine two.\n\n\n\nLine three."),
        ("Junk chars",     "The petitioner|filed|the case^^^before the court."),
        ("En-dash",        "AIR\u20132019\u2013SC\u20134521 (citation with en-dash)"),
        ("Tamil text",     "\u0b87\u0ba8\u0bcd\u0ba4 \u0bb5\u0bb4\u0b95\u0bcd\u0b95\u0bc1 \u0b89\u0b9a\u0bcd\u0b9a \u0ba8\u0bc0\u0ba4\u0bbf\u0bae\u0ba9\u0bcd\u0bb1\u0ba4\u0bcd\u0ba4\u0bbf\u0bb2\u0bcd."),
    ]
    for name, raw in samples:
        result = clean_text(raw)
        status = "OK" if "  " not in result and "\n\n\n" not in result else "WARN"
        print(f"\n  [{name}] {status}")
        print(f"    Before : {repr(raw[:60])}")
        print(f"    After  : {repr(result[:60])}")

    print("\n[2] Legal terms must be preserved:")
    legal   = "Section 138 N.I. Act. W.P.No.29162/2025. Rs.50,000/-. IPC 302. Art.21."
    cleaned = clean_text(legal)
    print(f"    Input  : {legal}")
    print(f"    Output : {cleaned}")
    for term in ["138", "29162", "50,000", "302", "21"]:
        print(f"    '{term}' -> {'PRESERVED' if term in cleaned else 'LOST'}")

    print("\n[3] Real judgment cleaning (3 records):")
    judgments = load_extracted_judgments(r"dataset\processed\cleaned_judgments.jsonl", limit=3)
    for j in judgments:
        r   = clean_judgment(j)
        pct = (r["chars_removed"] / r["char_count"] * 100) if r["char_count"] else 0
        ok  = "OK" if "  " not in r["cleaned_text"] else "WARN"
        print(f"    [{ok}] {j['doc_id'][-40:]}")
        print(f"          {r['char_count']:,} -> {r['cleaned_char_count']:,} chars  ({pct:.2f}% removed)")

    print("\n" + "=" * 55)
    print("  text_cleaning.py — DONE")
    print("=" * 55)

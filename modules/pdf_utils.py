"""
pdf_utils.py — Judgment PDF Text Extraction
-----------------------------------------------
Extracts plain text from an uploaded judgment PDF.

Primary parser : pypdf
Fallback       : PyMuPDF (fitz)

Used by the web UI's Summarize and Comparison pages.
"""

import os

# ──────────────────────────────────────────────
#  Court detection (fallback when the form is empty)
# ──────────────────────────────────────────────

import re as _re

_COURT_PATTERNS = [
    (_re.compile(r"supreme\s+court\s+of\s+india", _re.IGNORECASE), "Supreme Court of India"),
    (_re.compile(r"high\s+court\s+of\s+judicature\s+at\s+madras",  _re.IGNORECASE), "Madras High Court"),
    (_re.compile(r"high\s+court\s+of\s+delhi",      _re.IGNORECASE), "Delhi High Court"),
    (_re.compile(r"high\s+court\s+of\s+madras",      _re.IGNORECASE), "Madras High Court"),
    (_re.compile(r"high\s+court\s+of\s+bombay",      _re.IGNORECASE), "Bombay High Court"),
    (_re.compile(r"high\s+court\s+of\s+karnataka",   _re.IGNORECASE), "Karnataka High Court"),
    (_re.compile(r"high\s+court\s+of\s+kerala",      _re.IGNORECASE), "Kerala High Court"),
    (_re.compile(r"high\s+court\s+of\s+calcutta",    _re.IGNORECASE), "Calcutta High Court"),
    (_re.compile(r"high\s+court\s+for\s+the\s+state\s+of\s+telangana", _re.IGNORECASE), "Telangana High Court"),
    (_re.compile(r"high\s+court\s+of\s+gujarat",     _re.IGNORECASE), "Gujarat High Court"),
    (_re.compile(r"high\s+court\s+of\s+judicature\s+at\s+allahabad", _re.IGNORECASE), "Allahabad High Court"),
]

# Generic fallback: any 'high court' mention near a state keyword.
_HIGH_COURT_KEYWORDS = (
    ("madras",     "Madras"),
    ("bombay",     "Bombay"),
    ("delhi",      "Delhi"),
    ("karnataka",  "Karnataka"),
    ("kerala",     "Kerala"),
    ("calcutta",   "Calcutta"),
    ("telangana",  "Telangana"),
    ("gujarat",    "Gujarat"),
    ("allahabad",  "Allahabad"),
    ("punjab",     "Punjab & Haryana"),
)

_FILENAME_COURTS = (
    "Madras", "Bombay", "Delhi", "Karnataka", "Kerala", "Calcutta",
    "Gujarat", "Allahabad", "Punjab", "Telangana", "Supreme",
)


def detect_court(text: str, filename: str = None) -> str:
    """
    Best-effort detection of the deciding court from the judgment itself.

    Checks the opening text first (letterheads name the court), then a
    dataset-style filename prefix such as 'Madras__HCMA...pdf'.

    Returns a friendly court name, or an empty string when unknown.
    """
    head = (text or "")[:4000]
    head_l = head.lower()

    for pattern, name in _COURT_PATTERNS:
        if pattern.search(head):
            return name

    # Generic fallback: 'high court' plus a state keyword in the opening text.
    if "high court" in head_l or "high  court" in head_l:
        for keyword, court in _HIGH_COURT_KEYWORDS:
            if keyword in head_l:
                return f"{court} High Court"

    if "supreme court" in head_l:
        return "Supreme Court of India"

    name = str(filename or "")
    for court in _FILENAME_COURTS:
        if name.lower().startswith(court.lower() + "__") or \
                name.lower().startswith(court.lower() + "-") or \
                name.lower().startswith(court.lower() + "_"):
            return "Supreme Court of India" if court == "Supreme" else f"{court} High Court"

    return ""


MAX_CHARS = 120_000   # cap extracted text so prompts stay within limits


def pdf_to_text(pdf_path: str, max_chars: int = MAX_CHARS) -> str:
    """
    Extract text from a PDF file.

    Args:
        pdf_path : Path to the PDF file on disk.
        max_chars: Maximum characters to return (text is head-truncated).

    Returns:
        Extracted text string.

    Raises:
        FileNotFoundError, ValueError — missing file or no extractable text.
    """
    if not pdf_path or not str(pdf_path).strip():
        raise ValueError("No PDF file provided.")

    pdf_path = str(pdf_path)

    if not os.path.isfile(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    text = ""

    # Primary: pypdf
    try:
        from pypdf import PdfReader

        reader = PdfReader(pdf_path)
        pages = []
        for page in reader.pages:
            try:
                pages.append(page.extract_text() or "")
            except Exception:
                pages.append("")
        text = "\n".join(pages)

    except ImportError:
        # Fallback: PyMuPDF
        try:
            import fitz  # PyMuPDF

            with fitz.open(pdf_path) as doc:
                text = "\n".join(page.get_text() for page in doc)

        except ImportError:
            raise RuntimeError(
                "No PDF parser installed. Install pypdf or PyMuPDF "
                "(pip install pypdf PyMuPDF)."
            )

    text = text.strip()

    if not text:
        raise ValueError(
            "Could not extract any text from the PDF. "
            "It may be a scanned image requiring OCR."
        )

    if len(text) > max_chars:
        text = text[:max_chars]

    return text

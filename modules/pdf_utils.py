"""
pdf_utils.py — Judgment PDF Text Extraction
-----------------------------------------------
Extracts plain text from an uploaded judgment PDF.

Primary parser : pypdf
Fallback       : PyMuPDF (fitz)

Used by the web UI's Summarize and Comparison pages.
"""

import os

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

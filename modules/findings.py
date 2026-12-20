"""
findings.py — Key Findings & Legal Citations Extraction
---------------------------------------------------------
Backs the Summarize page's "Key Findings" and "Legal Citations" tabs.

* extract_key_findings(text)  -> markdown bullet list of the judgment's
  key findings, produced by Gemini from the judgment text.
* extract_citations(pdf_path) -> rows of (citation, page, paragraph)
  detected by scanning every PDF page for SCC/AIR/SC-style citations,
  statutes (sections of IPC/CrPC/NDPS/etc.), constitutional articles and
  "X v. Y" case names.
"""

import re

from modules.summarization import client
from modules.pdf_utils import pdf_to_text

MODEL = "gemini-3.5-flash-lite"

FINDINGS_PROMPT = """From the following Indian court judgment text, extract the key findings.

Return ONLY a markdown bullet list (each bullet one short sentence, max 8
bullets). Each bullet must state something the court actually held or found
in this judgment. Do not add anything not present in the text.

Judgment:
{judgment}
"""

# ---- citation patterns scanned page by page -----------------------------

_CITATION_PATTERNS = [
    # (2015) 3 SCC 483 / 2015 (3) SCC 483
    re.compile(r"\(?(\d{4})\)?\s*\(?\d*\)?\s*(SCC|SC|SCC\s*\(C\))\s*(\d+)", re.IGNORECASE),
    # AIR 2015 SC 123
    re.compile(r"\bAIR\s+\d{4}\s+[A-Z]*\s*\d+", re.IGNORECASE),
    # Section 302 IPC / s. 37 NDPS Act / Section 483 BNSS / Section 439 of Cr.P.C.
    re.compile(r"\b(?:Section|Sec\.?|S\.)\s*\d+[A-Z]*\s*(?:of\s+|of\s+the\s+)?"
               r"(?:IPC|Cr\.?P\.?C|NDPS(?:\s+Act)?|BNSS|BSA|IT\s+Act|Hindu\s+Marriage\s+Act"
               r"|Evidence\s+Act|Indian\s+Penal\s+Code|Code\s+of\s+Criminal\s+Procedure"
               r"|Domestic\s+Violence\s+Act|Arms\s+Act)", re.IGNORECASE),
    # Article 21 of the Constitution
    re.compile(r"\bArticle\s+\d+[A-Z]*\s+of\s+the\s+Constitution", re.IGNORECASE),
]

# "Petitioner v. State of Maharashtra" style case names (title case words).
_CASE_NAME = re.compile(
    r"\b([A-Z][A-Za-z.&'’]{2,}(?:\s+[A-Z][A-Za-z.&'’]{2,}){0,6}\s+v\.?\s+"
    r"[A-Z][A-Za-z.&'’]{2,}(?:\s+[A-Z][A-Za-z.&'’]{2,}){0,6})"
)

_MAX_ROWS = 25


def extract_key_findings(judgment_text: str) -> str:
    """
    Extract key findings as a markdown bullet list.

    Returns a short error note if Gemini fails, so the tab never breaks.
    """
    from google.genai import errors

    text = (judgment_text or "")[:60_000]

    if not text.strip():
        return "No judgment text available to extract findings."

    prompt = FINDINGS_PROMPT.format(judgment=text)

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL, contents=prompt
            )
            return (response.text or "").strip() or "No key findings could be extracted."

        except errors.ServerError:
            if attempt == 2:
                return "Key findings are unavailable right now — the Gemini server was busy. Try analysing again."
        except Exception:
            if attempt == 2:
                return "Key findings are unavailable right now due to a backend error. Try analysing again."

        import time
        time.sleep(5)

    return "Key findings are unavailable right now."


def _page_texts(pdf_path: str) -> list:
    """
    Return per-page extracted text, best effort.

    Primary: pypdf. Fallback: PyMuPDF. Last resort: a single page holding
    the whole document text (so citations still surface without page numbers).
    """
    pages = []

    try:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        pages = []
        for page in reader.pages:
            try:
                pages.append(page.extract_text() or "")
            except Exception:
                pages.append("")
        return pages
    except Exception:
        pass

    try:
        import pymupdf  # PyMuPDF

        with pymupdf.open(str(pdf_path)) as doc:
            pages = [page.get_text() for page in doc]
        return pages
    except Exception:
        pass

    try:
        return [pdf_to_text(pdf_path)]
    except Exception:
        return []


def extract_citations(pdf_path: str) -> list:
    """
    Scan the judgment PDF for legal citations.

    Returns rows of [citation, page, paragraph] for the UI dataframe.
    Page numbers come from the page the citation appears on; the paragraph
    column is left blank because PDFs carry no reliable paragraph numbers.
    """
    rows    = []
    seen    = set()

    for page_number, page_text in enumerate(_page_texts(pdf_path), start=1):
        page_text = page_text or ""

        for pattern in _CITATION_PATTERNS:
            for match in pattern.finditer(page_text):
                citation = " ".join(match.group(0).split())
                key = citation.lower()
                if key in seen:
                    continue
                seen.add(key)
                rows.append([citation, page_number, ""])

        for match in _CASE_NAME.finditer(page_text):
            citation = " ".join(match.group(1).split())
            words = citation.split()
            # Keep only plausible case names: 3–12 title-ish words and a 'v.'
            if not (3 <= len(words) <= 12):
                continue
            if not re.search(r"\bv\.?\s", citation):
                continue
            if len(citation) < 12 or len(citation) > 120:
                continue
            key = citation.lower()
            if key in seen:
                continue
            seen.add(key)
            rows.append([citation, page_number, ""])

        if len(rows) >= _MAX_ROWS:
            break

    return rows[:_MAX_ROWS]

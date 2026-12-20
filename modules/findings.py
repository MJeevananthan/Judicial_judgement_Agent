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

Deciding court (authoritative, never rename it): {court}

Return ONLY a markdown bullet list of 4–6 bullets. Rules:
- Each bullet is ONE short sentence, maximum 20 words.
- Each bullet states one distinct holding, finding or legal conclusion of
  the deciding court named above.
- Do not repeat the case background, and do not restate another bullet in
  different words.
- Do not mention any other court as deciding this case.
- Do not add anything not present in the text.

Judgment:
{judgment}
"""

# ---- citation patterns scanned page by page -----------------------------

_CITATION_PATTERNS = [
    # (2015) 3 SCC 483 / 2015 (3) SCC 483
    re.compile(r"\(?(\d{4})\)?\s*\(?\d*\)?\s*(SCC|SC|SCC\s*\(C\))\s*(\d+)", re.IGNORECASE),
    # AIR 2015 SC 123
    re.compile(r"\bAIR\s+\d{4}\s+[A-Z]*\s*\d+", re.IGNORECASE),
    # Section 302 IPC / s. 37 NDPS Act / Section 483 BNSS / Section 439 of
    # Cr.P.C. / Section 27(1)(d) of the Special Marriage Act
    re.compile(r"\b(?:Section|Sec\.?|S\.)\s*\d+(?:\([A-Za-z0-9]{1,4}\))*[A-Z]*\s*"
               r"(?:of\s+|of\s+the\s+)?"
               r"(?:IPC|Cr\.?P\.?C|NDPS(?:\s+Act)?|BNSS|BSA|IT\s+Act"
               r"|Special\s+Marriage\s+Act|Hindu\s+Marriage\s+Act|Hindu\s+Succession\s+Act"
               r"|Evidence\s+Act|Indian\s+Penal\s+Code|Code\s+of\s+Criminal\s+Procedure"
               r"|Family\s+Courts\s+Act|Domestic\s+Violence\s+Act|Arms\s+Act)", re.IGNORECASE),
    # Article 21 of the Constitution
    re.compile(r"\bArticle\s+\d+[A-Z]*\s+of\s+the\s+Constitution", re.IGNORECASE),
]

# "Petitioner v. State of Maharashtra" style case names (title case words).
_CASE_NAME = re.compile(
    r"\b([A-Z][A-Za-z.&'’]{2,}(?:\s+[A-Z][A-Za-z.&'’]{2,}){0,6}\s+v\.?\s+"
    r"[A-Z][A-Za-z.&'’]{2,}(?:\s+[A-Z][A-Za-z.&'’]{2,}){0,6})"
)

_MAX_ROWS = 25


def extract_key_findings(judgment_text: str, court: str = None) -> str:
    """
    Extract key findings as a markdown bullet list.

    When the deciding court is known it is shown as the first line and also
    forced into the model prompt so bullets never misname the court.

    Returns a short error note if Gemini fails, so the tab never breaks.
    """
    from google.genai import errors

    text = (judgment_text or "")[:60_000]

    if not text.strip():
        return "No judgment text available to extract findings."

    court_name = (court or "").strip() or "not identified"

    prompt = FINDINGS_PROMPT.format(
        judgment=text, court=court_name if court else "identify from the text"
    )

    header = f"**Deciding court:** {court_name}\n\n" if court else ""

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL, contents=prompt
            )
            body = (response.text or "").strip() or "No key findings could be extracted."
            return header + body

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

            # Trim noisy suffixes the regex sometimes captures.
            citation = re.sub(r"\s+(Anr\.?|Ors\.?)$", "", citation).strip()

            left, _, right = citation.partition(" v. ") if " v. " in citation \
                else citation.partition(" v.")
            left  = left.strip()
            right = right.strip()

            # Keep only plausible case names: both sides at least two
            # title-ish words, total 5–12 words.
            if not (len(left.split()) >= 2 and len(right.split()) >= 2):
                continue
            words = citation.split()
            if not (5 <= len(words) <= 12):
                continue
            if len(citation) < 15 or len(citation) > 120:
                continue
            key = citation.lower()
            if key in seen:
                continue
            seen.add(key)
            rows.append([citation, page_number, ""])

        if len(rows) >= _MAX_ROWS:
            break

    return rows[:_MAX_ROWS]

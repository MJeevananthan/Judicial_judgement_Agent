"""
comparison.py — Judgment Comparison via Gemini
--------------------------------------------------
Compares two judgment texts and returns similarities,
differences, and comparative legal reasoning.
"""

import re

from modules.summarization import generate_summary
from modules.pdf_utils import pdf_to_text

MAX_TEXT_CHARS = 40_000   # per judgment, to keep the prompt within limits


def compare_texts(text_a: str, text_b: str) -> tuple:
    """
    Compare two judgment texts.

    Returns:
        (similarities, differences, reasoning) tuple of strings.
    """
    text_a = (text_a or "")[:MAX_TEXT_CHARS]
    text_b = (text_b or "")[:MAX_TEXT_CHARS]

    prompt = f"""
Compare the following two Indian court judgments.

Return EXACTLY three sections, each starting with its marker on its own line:

===SIMILARITIES===
List the common legal principles, facts, and outcomes shared by both judgments.

===DIFFERENCES===
List the key differences between the two judgments: differing facts,
interpretations, holdings, or outcomes.

===REASONING===
Explain the comparative legal reasoning — how each court approached the
issues and why the outcomes differ or align.

Use simple and clear English. Do not add information not present in the texts.

JUDGMENT A:
{text_a}

JUDGMENT B:
{text_b}
"""

    raw = generate_summary(prompt)

    return _split_sections(raw)


def compare_files(file_a: str, file_b: str) -> tuple:
    """
    Compare two uploaded judgment PDFs.

    Returns:
        (status, similarities, differences, reasoning) tuple.
    """
    text_a = pdf_to_text(file_a)
    text_b = pdf_to_text(file_b)

    similarities, differences, reasoning = compare_texts(text_a, text_b)

    status = "Comparison complete — both judgments analysed."

    return status, similarities, differences, reasoning


def _split_sections(raw: str) -> tuple:
    """
    Split the model output into the three labelled sections.

    Falls back to placing the whole text in `similarities` with empty
    differences/reasoning when markers are missing, so the UI never breaks.
    """
    raw = raw or ""

    parts = re.split(r"===\s*SIMILARITIES\s*===|===\s*DIFFERENCES\s*===|===\s*REASONING\s*===", raw)

    if len(parts) >= 4:
        similarities = parts[1].strip()
        differences  = parts[2].strip()
        reasoning    = parts[3].strip()
    else:
        similarities = raw.strip()
        differences  = ""
        reasoning    = ""

    return similarities, differences, reasoning

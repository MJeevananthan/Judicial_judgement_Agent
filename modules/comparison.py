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


def compare_texts(text_a: str, text_b: str,
                  court_a: str = None, court_b: str = None) -> tuple:
    """
    Compare two judgment texts.

    Args:
        court_a / court_b: authoritative deciding courts for each judgment.
        Prevents the comparison from defaulting every case to the Supreme
        Court when the texts cite other courts.

    Returns:
        (similarities, differences, reasoning) tuple of strings.
    """
    text_a = (text_a or "")[:MAX_TEXT_CHARS]
    text_b = (text_b or "")[:MAX_TEXT_CHARS]

    courts_block = ""
    if court_a or court_b:
        courts_block = (
            "\nDeciding courts (authoritative — use these names and do not "
            "rename either judgment's court, even when the texts cite other "
            "courts such as the Supreme Court):\n"
            f"Judgment A: {court_a or 'unknown'}\n"
            f"Judgment B: {court_b or 'unknown'}\n"
        )

    prompt = f"""
Compare the following two Indian court judgments.
{courts_block}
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


def compare_files(file_a: str, file_b: str,
                  court_a: str = None, court_b: str = None) -> tuple:
    """
    Compare two uploaded judgment PDFs.

    Args:
        file_a / file_b : uploaded PDF paths.
        court_a / court_b: courts chosen in the UI; when missing they are
            resolved by the trained Random Forest classifier, then by
            letterhead/filename detection.

    Returns:
        (status, similarities, differences, reasoning) tuple.
    """
    text_a = pdf_to_text(file_a)
    text_b = pdf_to_text(file_b)

    if not court_a:
        from modules.court_classifier import predict_court
        from modules.pdf_utils import detect_court

        name_a = str(file_a).rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
        court_a = predict_court(text_a) or detect_court(text_a, name_a)

    if not court_b:
        from modules.court_classifier import predict_court
        from modules.pdf_utils import detect_court

        name_b = str(file_b).rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
        court_b = predict_court(text_b) or detect_court(text_b, name_b)

    similarities, differences, reasoning = compare_texts(
        text_a, text_b, court_a=court_a, court_b=court_b
    )

    status = (
        "Comparison complete — "
        f"Judgment A: {court_a or 'court unknown'} | "
        f"Judgment B: {court_b or 'court unknown'}."
    )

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

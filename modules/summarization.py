
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)


import time
from google.genai import errors

def generate_summary(judgment_text, meta=None):
    """
    Summarize a judgment.

    meta (optional) may carry authoritative case details the UI collected:
        {"court": ..., "case_number": ..., "judgment_date": ..., "category": ...}
    These override anything the model might guess from the text.
    """
    meta = meta or {}

    detail_lines = []
    if meta.get("court"):
        detail_lines.append(f"Court (authoritative, do not change): {meta['court']}")
    if meta.get("case_number"):
        detail_lines.append(f"Case number: {meta['case_number']}")
    if meta.get("judgment_date"):
        detail_lines.append(f"Judgment date: {meta['judgment_date']}")
    if meta.get("category"):
        detail_lines.append(f"Case category: {meta['category']}")

    details_block = ""
    if detail_lines:
        details_block = (
            "\nCase details provided by the user (authoritative):\n"
            + "\n".join(detail_lines)
            + "\nUse these details for the court name, case number and date. "
            "Do NOT infer or change the court from the judgment text — even if "
            "the text mentions other courts such as the Supreme Court, describe "
            "this judgment as decided by the court given above. "
            "When a court is given above, the first sentence of 'Case "
            "Background' must name that exact court, and the summary must "
            "never call this judgment a Supreme Court judgment unless that "
            "court is listed above.\n"
        )

    prompt = f"""
    Summarize the following Indian court judgment.
{details_block}
    Include:
    1. Case Background
    2. Main Legal Issues
    3. Court's Reasoning
    4. Final Judgment

    Keep the ENTIRE summary under 220 words. Each section must be only 2–3
    sentences. Do not repeat the same fact, phrase or holding in more than one
    section — every section must add new information only.

    Use simple and clear English.
    Do not add information that is not present in the judgment.

    Judgment:
    {judgment_text}
    """

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt
            )
            return response.text

        except errors.ServerError as exc:
            if attempt == 2:
                raise RuntimeError(f"Gemini server error after retries: {exc}") from exc

            print("Gemini server busy. Retrying...")
            time.sleep(5)

        except Exception as exc:
            if attempt == 2:
                raise RuntimeError(f"Gemini API failed after retries: {exc}") from exc

            print(f"Gemini call failed ({exc}). Retrying...")
            time.sleep(5)
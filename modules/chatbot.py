"""
chatbot.py — Conversational Chat Backend (ChatGPT-style)
----------------------------------------------------------
A friendly chat assistant powered by Gemini. Talks normally for
greetings and small talk, answers legal doubts conversationally, and
adds real judgment references only when the retrieval index has
genuinely relevant matches.
"""

import time

from google.genai import errors

# Reuse the Gemini client (and .env loading) from the summarization module.
from modules.summarization import client

MODEL = "gemini-3.5-flash-lite"
MAX_HISTORY_TURNS = 8      # conversation turns sent as context
CONTEXT_CHARS       = 700  # per retrieved chunk
MIN_SIMILARITY      = 0.45 # only cite chunks at least this similar


SYSTEM_PROMPT = """You are LEXORA AI, a friendly legal assistant chatbot for
Indian law, built on a database of court judgments.

How to talk:
- Reply like a normal chat assistant: warm, natural, and concise.
- If the user just says hi / hello / thanks, greet them briefly and ask how
  you can help. Do NOT produce reports, headings, or judgment summaries for
  small talk.
- For legal questions, answer directly in a conversational flow (short
  paragraphs or a compact list at most). Explain the law simply, including
  specific sections and acts when relevant.
- If retrieved judgment excerpts are provided below and they are relevant,
  use them in your answer and mention their case numbers/courts briefly.
- If the excerpts are not relevant or none are provided, still answer from
  established Indian law, and add one short line: 'Note: general legal
  information, not from retrieved judgments.'
- Never invent case citations, section numbers, or quotes.
- Keep answers reasonably short unless the user asks for detail.
"""


def _build_transcript(history):
    """Turn recent chat history into a plain transcript for the model."""
    turns = []
    for msg in list(history or [])[-MAX_HISTORY_TURNS:]:
        role = "User" if msg.get("role") == "user" else "LEXORA"
        turns.append(f"{role}: {msg.get('text', '')}")
    return "\n".join(turns)


def _retrieve_context(question):
    """
    Retrieve relevant judgment chunks (best-effort).

    Returns (context_text, results) — context may be empty, results are the
    chunks actually used so the UI can cite them.
    """
    context_parts = []
    used_results = []

    try:
        from modules.rag_service import get_rag

        rag = get_rag()

        if rag is not None:
            from modules.embedding import semantic_search

            hits = semantic_search(
                question, rag.index, rag.metadata, top_k=3, search_k=12
            )

            for hit in hits:
                score = hit.get("similarity") or 0
                if score is None or float(score) < MIN_SIMILARITY:
                    continue

                excerpt = " ".join(str(hit.get("chunk_text") or "").split())
                excerpt = excerpt[:CONTEXT_CHARS]

                context_parts.append(
                    f"[{hit.get('case_number') or hit.get('doc_id', 'Judgment')} | "
                    f"{hit.get('court_name', '')} | {hit.get('judgment_date', '')}]\n"
                    f"{excerpt}"
                )
                used_results.append(hit)
    except Exception as exc:
        print(f"[chatbot] Retrieval unavailable: {exc}")

    return "\n\n".join(context_parts), used_results


def chat_reply(history, question):
    """
    Generate the next chatbot reply.

    Args:
        history : chat message dicts (role, text, time) so far.
        question : the user's new message.

    Returns:
        {"answer": str, "results": [chunk dicts used]}
    """
    question = (question or "").strip()

    if not question:
        return {"answer": "Please type a message 🙂", "results": []}

    context, results = _retrieve_context(question)

    transcript = _build_transcript(
        [m for m in (history or []) if m.get("role") in ("user", "bot")]
    )

    prompt = f"""{SYSTEM_PROMPT}

Conversation so far:
{transcript or '(new conversation)'}

User's new message:
{question}
"""

    if context:
        prompt += f"""
Retrieved judgment excerpts (use only if relevant):
{context}
"""


    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt
            )
            return {"answer": (response.text or "").strip(), "results": results}

        except errors.ServerError as exc:
            if attempt == 2:
                return {
                    "answer": f"Gemini server is busy right now. Please try again in a moment. ({exc})",
                    "results": [],
                }
            print("Gemini server busy. Retrying...")
            time.sleep(5)

        except Exception as exc:
            if attempt == 2:
                return {"answer": f"AI backend error: {exc}", "results": []}
            print(f"Gemini call failed ({exc}). Retrying...")
            time.sleep(5)

    return {"answer": "I could not process that. Please try again.", "results": []}

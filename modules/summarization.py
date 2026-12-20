
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)


import time
from google.genai import errors

def generate_summary(judgment_text):
    prompt = f"""
    Summarize the following Indian court judgment.

    Include:
    1. Case Background
    2. Main Legal Issues
    3. Court's Reasoning
    4. Final Judgment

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

        except errors.ServerError:
            if attempt == 2:
                raise

            print("Gemini server busy. Retrying...")
            time.sleep(5)
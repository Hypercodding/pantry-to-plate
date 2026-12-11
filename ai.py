# ai.py
# The ONLY job of the AI: understand what the user has.
# It reads a fridge photo and/or messy text and returns a list of ingredient words.
# Example: "2 anday, thore chawal" -> ["anda", "chawal"]
# Picking and sorting recipes is NOT done by AI. That is our algorithm (algorithm.py).

import base64
import json
import os

import httpx
from dotenv import load_dotenv

from algorithm import clean_word, clean_words

load_dotenv()

PROMPT = """Find every food ingredient in this fridge photo and/or text from a Pakistani user.
Text can be English or Urdu in English letters (anda, chawal, pyaaz), with spelling mistakes.
Return ONLY a JSON list of short lowercase ingredient names, no amounts.
Example: ["anda", "chawal", "pyaaz", "tel", "namak"]"""


def read_ingredients(text, photo_bytes=None, photo_type="image/jpeg"):
    """Returns a list of words. Raises an error if a photo can't be read."""
    api_key = os.getenv("GEMINI_API_KEY", "")
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    # No AI key: we can still split typed text ourselves, but we can't read photos
    if not api_key:
        if photo_bytes:
            raise Exception("Photo reading needs a Gemini API key. Please type your ingredients.")
        return clean_words(text)

    # Build the request for Gemini: our instructions + the text + the photo
    parts = [{"text": PROMPT}]
    if text:
        parts.append({"text": "User typed: " + text})
    if photo_bytes:
        parts.append({"inline_data": {"mime_type": photo_type, "data": base64.b64encode(photo_bytes).decode()}})

    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        response = httpx.post(
            url,
            headers={"x-goog-api-key": api_key},
            json={"contents": [{"parts": parts}], "generationConfig": {"responseMimeType": "application/json"}},
            timeout=40,
        )
        answer = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        words = [clean_word(w) for w in json.loads(answer)]
        return [w for w in words if w]
    except Exception as error:
        print("AI error:", error)
        if text and not photo_bytes:
            return clean_words(text)  # AI failed, but we can still split the typed text
        raise Exception("We couldn't read the photo. Please try again or type your ingredients.")

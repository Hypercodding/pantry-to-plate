# ai.py
# Everything the AI does in Pantry to Plate:
#   1. read_ingredients() -> understands a fridge photo or messy text
#   2. ask_wizard()       -> answers cooking questions (swaps, simple steps)
# The AI never picks or sorts recipes. That is done by algorithm.py.
#
# We call the Google Gemini API with a normal HTTP request (httpx).
# If there is no GEMINI_API_KEY the app still works:
#   - typed text is split into words without AI
#   - photo reading and the wizard chat say "AI is resting"

import base64
import json
import os
import re

import httpx
from dotenv import load_dotenv

from .algorithm import clean_word, clean_words

load_dotenv()


class AiUnavailableError(Exception):
    """Raised when the AI can't be used (no key, no internet, API error)."""


def api_key():
    return os.getenv("GEMINI_API_KEY", "")


def ai_enabled():
    return bool(api_key())


def call_gemini(parts, want_json=False):
    """Sends a request to Gemini and returns the text of its answer."""
    if not ai_enabled():
        raise AiUnavailableError("No GEMINI_API_KEY set")

    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2} if want_json else {"temperature": 0.6},
    }
    try:
        res = httpx.post(url, json=body, headers={"x-goog-api-key": api_key()}, timeout=40)
    except httpx.HTTPError as err:
        raise AiUnavailableError(f"Could not reach Gemini: {err}")
    if res.status_code != 200:
        raise AiUnavailableError(f"Gemini error {res.status_code}: {res.text[:200]}")

    data = res.json()
    try:
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]).strip()
    except (KeyError, IndexError):
        raise AiUnavailableError("Gemini sent an empty answer")


READ_PROMPT = """You help a recipe app in Pakistan.
Find every FOOD INGREDIENT in the input (a fridge photo and/or text the user typed).
Text can be English, Urdu written in English letters (anda, chawal, pyaaz), or mixed, with spelling mistakes.
Rules:
- Return ONLY a JSON array of strings.
- One short ingredient name per item, lowercase, no amounts or numbers ("2 anday" -> "anda").
- Keep the user's own word when they typed one (keep "chawal", don't change it to "rice").
- For things you see in a photo, use the simple English name ("egg", "tomato").
- Ignore anything that is not food (containers, shelves, brands).
Example: ["anda", "chawal", "pyaaz", "tel", "namak"]"""


def read_ingredients(text="", image_bytes=None, mime_type="image/jpeg"):
    """Returns {"words": [...], "usedAI": True/False}"""
    # No AI: typed text still works, photos don't
    if not ai_enabled():
        if image_bytes:
            raise AiUnavailableError("Photo reading needs the AI key")
        return {"words": clean_words(text), "usedAI": False}

    parts = [{"text": READ_PROMPT}]
    if text:
        parts.append({"text": "User typed: " + text})
    if image_bytes:
        parts.append({"inline_data": {"mime_type": mime_type, "data": base64.b64encode(image_bytes).decode()}})

    try:
        answer = call_gemini(parts, want_json=True)
        items = json.loads(answer)
        if not isinstance(items, list):
            items = []
        words = []
        for item in items:
            word = clean_word(item)
            if len(word) > 1 and word not in words:
                words.append(word)
        return {"words": words, "usedAI": True}
    except (AiUnavailableError, json.JSONDecodeError) as err:
        print("AI read failed:", err)
        # AI failed: fall back to simple splitting for text, give up for photos
        if text and not image_bytes:
            return {"words": clean_words(text), "usedAI": False}
        raise AiUnavailableError(str(err))


# A few ready answers used when the AI is not available: (pattern, answer)
SIMPLE_SWAPS = [
    (r"\bsoy", "Koi baat nahi! Thora sa sirka (vinegar) aur ek chutki namak daal dein, ya bilkul chhor dein."),
    (r"\b(tamatar|tomato)", "Tamatar ki jagah thora sa dahi ya ek chutki amchoor use kar sakte hain."),
    (r"\b(dahi|yogurt|yoghurt)", "Dahi ki jagah thora sa nimbu ka ras aur doodh mila kar use karein."),
    (r"\b(pyaaz|pyaz|onion)", "Pyaaz nahi hai? Dish phir bhi ban jayegi, bas thora sa lehsan zyada daal dein."),
    (r"\b(tel|oil)\b", "Tel ki jagah ghee ya makhan bhi chalega."),
]


def ask_wizard(recipe, question, have_names=None):
    """Answers a cooking question about one recipe. Returns {"answer": ..., "usedAI": ...}"""
    if not ai_enabled():
        q = question.lower()
        for pattern, answer in SIMPLE_SWAPS:
            if re.search(pattern, q):
                return {"answer": answer, "usedAI": False}
        raise AiUnavailableError("No GEMINI_API_KEY set")

    prompt = f"""You are the friendly "Kitchen Wizard" of the Pantry to Plate app in Pakistan.
Answer the user's cooking question about this recipe in 2 to 4 short, simple sentences.
Reply in the same language style the user used (Roman Urdu or English). Suggest easy swaps
with things a Pakistani home kitchen usually has. Only talk about cooking.

Recipe: {recipe["name"]}
Ingredients: {", ".join(i["name"] for i in recipe["ingredients"])}
Steps: {" | ".join(recipe["steps"])}
User already has: {", ".join(have_names or []) or "unknown"}

Question: {question}"""
    return {"answer": call_gemini([{"text": prompt}]), "usedAI": True}

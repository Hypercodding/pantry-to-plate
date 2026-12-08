# routers/pantry.py
# Step 1 of the user flow: what does the user have?
#   GET  /api/pantry/status -> is the AI (photo reading) turned on?
#   POST /api/pantry/read   -> AI reads a photo and/or text, returns words
#   POST /api/pantry/match  -> turns words into real ingredients using synonyms

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel

from ..ai import AiUnavailableError, ai_enabled, read_ingredients
from ..algorithm import clean_word
from ..db import get_db
from ..errors import ApiError

router = APIRouter(prefix="/api/pantry", tags=["pantry"])

MAX_PHOTO_BYTES = 8 * 1024 * 1024
PHOTO_TYPES = {"image/jpeg", "image/png", "image/webp"}


@router.get("/status")
def status():
    return {"aiEnabled": ai_enabled()}


@router.post("/read")
def read(text: str = Form(""), photo: Optional[UploadFile] = File(None)):
    text = text[:1000]
    image_bytes = None
    mime_type = "image/jpeg"

    if photo is not None and photo.filename:
        if photo.content_type not in PHOTO_TYPES:
            raise ApiError(400, "Please upload a JPG, PNG or WEBP photo.")
        image_bytes = photo.file.read()  # kept in memory only, never saved
        mime_type = photo.content_type
        if len(image_bytes) > MAX_PHOTO_BYTES:
            raise ApiError(413, "Photo is too big. Max 8 MB.")

    if not text.strip() and not image_bytes:
        raise ApiError(400, "Add a photo or type your ingredients.")

    try:
        result = read_ingredients(text=text, image_bytes=image_bytes, mime_type=mime_type)
    except AiUnavailableError:
        raise ApiError(503, "ai_resting", "Photo reading is resting. Please type your ingredients instead.")

    if not result["words"]:
        raise ApiError(422, "blurry", "We could not find any ingredients. Try again with the light on, or type them.")
    return result


class MatchBody(BaseModel):
    words: List[str] = []


@router.post("/match")
def match(body: MatchBody):
    words = []
    for w in body.words:
        word = clean_word(w)
        if word and word not in words:
            words.append(word)
    words = words[:50]
    if not words:
        raise ApiError(400, "Your list is empty.")

    db = get_db()

    # ONE query finds every ingredient whose name or synonyms contain any of the words
    found = list(db.ingredients.find({
        "isActive": True,
        "$or": [{"name": {"$in": words}}, {"synonyms": {"$in": words}}],
    }))

    matched, unknown = [], []
    for word in words:
        ing = next((i for i in found if i["name"] == word or word in i["synonyms"]), None)
        if ing:
            matched.append({
                "word": word, "id": str(ing["_id"]), "name": ing["name"],
                "displayName": ing["displayName"], "urduName": ing.get("urduName", ""),
            })
        else:
            unknown.append(word)

    # Remember unknown words for the admin ("Words we didn't know")
    now = datetime.now(timezone.utc)
    for word in unknown:
        db.unknownWords.update_one(
            {"word": word},
            {"$inc": {"timesSeen": 1}, "$set": {"lastSeenAt": now}, "$setOnInsert": {"status": "new", "firstSeenAt": now}},
            upsert=True,
        )

    return {"matched": matched, "unknown": unknown}

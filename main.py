# main.py
# The Pantry to Plate website. Run:  uvicorn main:app --reload
#
# The 3 parts of the project:
#   AI        -> ai.py         understands the photo / typed text
#   DATABASE  -> database.py   MongoDB: users, ingredients, recipes
#   ALGORITHM -> algorithm.py  scores, groups and the shopping tip

import os
from typing import List, Optional
from urllib.parse import quote, urlencode

from fastapi import FastAPI, File, Form, Query, Request, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

import admin
from ai import read_ingredients
from algorithm import group_results, shopping_tip
from database import check_password, db, hash_password, to_id
from web import get_user, page, safe_link

app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SECRET_KEY", "change-me"))
app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(admin.router)


def match_words(words):
    """DATABASE: turns words into real ingredients using names and synonyms.
    'anda' -> Egg, 'chawal' -> Rice. Words we don't know are returned separately."""
    found = list(db.ingredients.find({"$or": [{"name": {"$in": words}}, {"synonyms": {"$in": words}}]}))
    matched, unknown = [], []
    for word in words:
        ingredient = None
        for ing in found:
            if ing["name"] == word or word in ing["synonyms"]:
                ingredient = ing
        if ingredient is None:
            unknown.append(word)
        elif ingredient not in [m["ingredient"] for m in matched]:
            matched.append({"word": word, "ingredient": ingredient})
    return matched, unknown


# ---------------- Step 1: Home (type or upload a photo) ----------------
@app.get("/")
def home(request: Request):
    return page(request, "home.html")


# ---------------- Step 2: AI reads it, then the user confirms the list ----------------
@app.post("/find")
def find(request: Request, text: str = Form(""), photo: Optional[UploadFile] = File(None)):
    photo_bytes = None
    photo_type = "image/jpeg"
    if photo is not None and photo.filename:
        photo_bytes = photo.file.read()
        photo_type = photo.content_type

    if not text.strip() and not photo_bytes:
        return page(request, "home.html", {"error": "Please type your ingredients or upload a photo."})

    try:
        words = read_ingredients(text, photo_bytes, photo_type)   # AI
    except Exception as error:
        return page(request, "home.html", {"error": str(error), "text": text})

    if not words:
        return page(request, "home.html", {"error": "We couldn't find any ingredients. Please try again.", "text": text})

    matched, unknown = match_words(words)                         # DATABASE
    return page(request, "confirm.html", {"matched": matched, "unknown": unknown})


# ---------------- Step 3: Results (our ALGORITHM) ----------------
@app.get("/results")
def results(request: Request, ids: List[str] = Query([])):
    object_ids = [to_id(i) for i in ids if to_id(i)]
    if not object_ids:
        return RedirectResponse("/", status_code=303)

    # DATABASE: recipes that use at least one of the user's ingredients
    recipes = list(db.recipes.find({"isPublished": True, "ingredients.ingredientId": {"$in": object_ids}}))
    my_ingredients = list(db.ingredients.find({"_id": {"$in": object_ids}}))

    # ALGORITHM: score every recipe, sort, put in 3 groups, find the shopping tip
    have_ids = set(str(i) for i in object_ids)
    scored, groups = group_results(recipes, have_ids)
    tip = shopping_tip(scored)

    return page(request, "results.html", {
        "groups": groups, "tip": tip, "total": len(scored),
        "my_ingredients": my_ingredients, "query": urlencode([("ids", i) for i in have_ids]),
    })


# ---------------- Recipe page ----------------
@app.get("/recipe/{slug}")
def recipe_page(request: Request, slug: str, ids: List[str] = Query([])):
    recipe = db.recipes.find_one({"slug": slug, "isPublished": True})
    if recipe is None:
        return RedirectResponse("/", status_code=303)

    user = get_user(request)
    is_favourite = user is not None and recipe["_id"] in user["favourites"]
    return page(request, "recipe.html", {
        "recipe": recipe, "have_ids": set(ids), "is_favourite": is_favourite,
        "query": urlencode([("ids", i) for i in ids]),
    })


@app.post("/favourite/{slug}")
def toggle_favourite(request: Request, slug: str, back: str = Form("/")):
    back = safe_link(back)
    user = get_user(request)
    if user is None:
        return RedirectResponse("/login?next=" + quote(back), status_code=303)

    recipe = db.recipes.find_one({"slug": slug})
    if recipe["_id"] in user["favourites"]:
        db.users.update_one({"_id": user["_id"]}, {"$pull": {"favourites": recipe["_id"]}})
    else:
        db.users.update_one({"_id": user["_id"]}, {"$addToSet": {"favourites": recipe["_id"]}})
    return RedirectResponse(back, status_code=303)


@app.get("/favourites")
def favourites(request: Request):
    user = get_user(request)
    if user is None:
        return RedirectResponse("/login?next=/favourites", status_code=303)
    recipes = list(db.recipes.find({"_id": {"$in": user["favourites"]}}))
    return page(request, "favourites.html", {"recipes": recipes})


# ---------------- Login, sign up, log out ----------------
@app.get("/login")
def login_form(request: Request, next: str = "/"):
    return page(request, "login.html", {"next": next})


@app.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...), next: str = Form("/")):
    user = db.users.find_one({"email": email.strip().lower()})
    if user is None or not check_password(password, user["passwordHash"]):
        return page(request, "login.html", {"next": next, "error": "Wrong email or password."})
    request.session["user_id"] = str(user["_id"])
    return RedirectResponse(safe_link(next), status_code=303)


@app.get("/signup")
def signup_form(request: Request, next: str = "/"):
    return page(request, "signup.html", {"next": next})


@app.post("/signup")
def signup(request: Request, name: str = Form(...), email: str = Form(...), password: str = Form(...), next: str = Form("/")):
    email = email.strip().lower()
    if len(password) < 6:
        return page(request, "signup.html", {"next": next, "error": "Password must be at least 6 characters."})
    if db.users.find_one({"email": email}):
        return page(request, "signup.html", {"next": next, "error": "This email is already registered. Please log in."})

    result = db.users.insert_one({
        "name": name.strip(), "email": email, "passwordHash": hash_password(password),
        "role": "user", "favourites": [],
    })
    request.session["user_id"] = str(result.inserted_id)
    return RedirectResponse(safe_link(next), status_code=303)


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)

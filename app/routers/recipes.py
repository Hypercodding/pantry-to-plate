# routers/recipes.py
#   POST /api/recipes/search      -> scored recipes in 3 groups + shopping tip
#   GET  /api/recipes/{slug}      -> one recipe for the detail page
#   POST /api/recipes/{slug}/ask  -> Kitchen Wizard (AI) question about a recipe

from typing import List

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..ai import AiUnavailableError, ask_wizard
from ..algorithm import group_results, shopping_tip
from ..auth import current_user
from ..db import get_db, to_object_id
from ..errors import ApiError

router = APIRouter(prefix="/api/recipes", tags=["recipes"])


def card(r):
    """Small version of a scored recipe for the results page."""
    recipe = r["recipe"]
    return {
        "id": str(recipe["_id"]), "name": recipe["name"], "slug": recipe["slug"],
        "imageUrl": recipe.get("imageUrl", ""), "timeMinutes": recipe["timeMinutes"],
        "score": r["score"], "gotPoints": r["gotPoints"], "totalPoints": r["totalPoints"],
        "missing": r["missing"],
    }


class SearchBody(BaseModel):
    ingredientIds: List[str] = []


@router.post("/search")
def search(body: SearchBody):
    ids = [oid for oid in (to_object_id(i) for i in body.ingredientIds) if oid]
    if not ids:
        raise ApiError(400, "No ingredients to search with.")

    # DATABASE: fetch recipes that use at least one of the user's ingredients
    recipes = list(get_db().recipes.find(
        {"isPublished": True, "ingredients.ingredientId": {"$in": ids}},
        {"name": 1, "slug": 1, "imageUrl": 1, "timeMinutes": 1, "ingredients": 1, "totalPoints": 1},
    ))

    # ALGORITHM: score, sort, group and find the shopping tip
    have_ids = {str(i) for i in ids}
    scored, groups = group_results(recipes, have_ids)

    return {
        "total": len(scored),
        "groups": {name: [card(r) for r in items] for name, items in groups.items()},
        "tip": shopping_tip(scored),
    }


def average_rating(recipe):
    if recipe.get("ratingCount"):
        return round(recipe["ratingTotal"] / recipe["ratingCount"], 1)
    return None


@router.get("/{slug}")
def detail(slug: str, user=Depends(current_user)):
    recipe = get_db().recipes.find_one({"slug": slug, "isPublished": True})
    if not recipe:
        raise ApiError(404, "Recipe not found.")

    is_favourite = bool(user) and recipe["_id"] in user.get("favourites", [])
    return {
        "recipe": {
            "id": str(recipe["_id"]), "name": recipe["name"], "slug": recipe["slug"],
            "description": recipe.get("description", ""), "imageUrl": recipe.get("imageUrl", ""),
            "timeMinutes": recipe["timeMinutes"], "mealType": recipe.get("mealType", ""),
            "steps": recipe["steps"],
            "ingredients": [
                {"id": str(i["ingredientId"]), "name": i["name"], "points": i["points"], "isOptional": i["isOptional"]}
                for i in recipe["ingredients"]
            ],
            "totalPoints": recipe["totalPoints"],
            "averageRating": average_rating(recipe),
            "ratingCount": recipe.get("ratingCount", 0),
        },
        "isFavourite": is_favourite,
    }


class AskBody(BaseModel):
    question: str = ""
    haveNames: List[str] = []


@router.post("/{slug}/ask")
def ask(slug: str, body: AskBody):
    question = body.question.strip()[:300]
    if not question:
        raise ApiError(400, "Please type a question.")

    recipe = get_db().recipes.find_one({"slug": slug, "isPublished": True})
    if not recipe:
        raise ApiError(404, "Recipe not found.")

    try:
        return ask_wizard(recipe, question, body.haveNames)
    except AiUnavailableError:
        raise ApiError(503, "ai_resting", "The Kitchen Wizard is resting right now. Please try again later.")

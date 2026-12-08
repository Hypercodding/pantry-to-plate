# routers/me.py  (logged-in users only)
#   GET    /api/me/kitchen                -> My Kitchen page data
#   POST   /api/me/favourites             -> add a favourite
#   DELETE /api/me/favourites/{recipe_id} -> remove a favourite
#   POST   /api/me/cooked                 -> "Maine yeh banaya" + star rating

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..auth import require_login
from ..db import get_db, to_object_id
from ..errors import ApiError

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("/kitchen")
def kitchen(user=Depends(require_login)):
    db = get_db()

    # Favourite recipes
    favourites = list(db.recipes.find(
        {"_id": {"$in": user.get("favourites", [])}, "isPublished": True},
        {"name": 1, "slug": 1, "imageUrl": 1, "timeMinutes": 1},
    ))

    # Cooking history, newest first
    history = list(db.cookingHistory.find({"userId": user["_id"]}).sort("cookedAt", -1).limit(20))
    cooked_count = db.cookingHistory.count_documents({"userId": user["_id"]})

    # "Because you loved ..." -> take the best-rated (or latest) recipe the user cooked
    # and find other recipes that share its main (3-point) ingredients
    similar, based_on = [], None
    if history:
        best = max(history, key=lambda h: h.get("rating") or 0)
        base = db.recipes.find_one({"_id": best["recipeId"]})
        if base:
            based_on = base["name"]
            main_ids = [i["ingredientId"] for i in base["ingredients"] if i["points"] == 3]
            similar = list(db.recipes.find(
                {"isPublished": True, "_id": {"$ne": base["_id"]}, "ingredients.ingredientId": {"$in": main_ids}},
                {"name": 1, "slug": 1},
            ).limit(3))

    return {
        "user": {"name": user["name"], "email": user["email"]},
        "stats": {"favourites": len(favourites), "cooked": cooked_count},
        "favourites": [
            {"id": str(r["_id"]), "name": r["name"], "slug": r["slug"], "imageUrl": r.get("imageUrl", ""), "timeMinutes": r["timeMinutes"]}
            for r in favourites
        ],
        "history": [
            {"id": str(h["_id"]), "recipeName": h["recipeName"], "recipeId": str(h["recipeId"]),
             "rating": h.get("rating"), "cookedAt": h["cookedAt"].replace(tzinfo=timezone.utc).isoformat()}
            for h in history
        ],
        "similar": [{"name": r["name"], "slug": r["slug"]} for r in similar],
        "basedOn": based_on,
    }


class FavouriteBody(BaseModel):
    recipeId: str = ""


@router.post("/favourites")
def add_favourite(body: FavouriteBody, user=Depends(require_login)):
    recipe_id = to_object_id(body.recipeId)
    if not recipe_id:
        raise ApiError(400, "Invalid recipe.")
    db = get_db()
    if not db.recipes.find_one({"_id": recipe_id}):
        raise ApiError(404, "Recipe not found.")

    # $addToSet never adds the same recipe twice
    db.users.update_one(
        {"_id": user["_id"]},
        {"$addToSet": {"favourites": recipe_id}, "$set": {"updatedAt": datetime.now(timezone.utc)}},
    )
    return {"ok": True}


@router.delete("/favourites/{recipe_id}")
def remove_favourite(recipe_id: str, user=Depends(require_login)):
    oid = to_object_id(recipe_id)
    if not oid:
        raise ApiError(400, "Invalid recipe.")
    get_db().users.update_one(
        {"_id": user["_id"]},
        {"$pull": {"favourites": oid}, "$set": {"updatedAt": datetime.now(timezone.utc)}},
    )
    return {"ok": True}


class CookedBody(BaseModel):
    recipeId: str = ""
    rating: Optional[int] = None   # 1-5, or None if skipped


@router.post("/cooked", status_code=201)
def cooked(body: CookedBody, user=Depends(require_login)):
    recipe_id = to_object_id(body.recipeId)
    if not recipe_id:
        raise ApiError(400, "Invalid recipe.")
    rating = body.rating if body.rating in (1, 2, 3, 4, 5) else None

    db = get_db()
    recipe = db.recipes.find_one({"_id": recipe_id})
    if not recipe:
        raise ApiError(404, "Recipe not found.")

    db.cookingHistory.insert_one({
        "userId": user["_id"], "recipeId": recipe_id, "recipeName": recipe["name"],
        "rating": rating, "cookedAt": datetime.now(timezone.utc),
    })
    if rating is not None:
        db.recipes.update_one({"_id": recipe_id}, {"$inc": {"ratingTotal": rating, "ratingCount": 1}})
    return {"ok": True}

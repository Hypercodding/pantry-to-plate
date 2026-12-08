# routers/admin.py  (admins only)
# Dashboard numbers, ingredients + synonyms, recipes, and unknown words.

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..algorithm import calc_total_points, clean_word, slugify
from ..auth import require_admin
from ..db import get_db, to_object_id
from ..errors import ApiError

# Every route in this file needs an admin
router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])

CATEGORIES = ["grain", "protein", "vegetable", "dairy", "spice", "oil", "fruit", "other"]
MEAL_TYPES = ["breakfast", "lunch", "dinner", "snack"]


def now():
    return datetime.now(timezone.utc)


# ---------- Dashboard ----------
@router.get("/stats")
def stats():
    db = get_db()
    ingredients = list(db.ingredients.find({}, {"synonyms": 1}))
    return {
        "recipes": db.recipes.count_documents({}),
        "ingredients": len(ingredients),
        "synonyms": sum(len(i["synonyms"]) for i in ingredients),
        "users": db.users.count_documents({"role": "user"}),
        "newWords": db.unknownWords.count_documents({"status": "new"}),
    }


# ---------- Ingredients ----------
def ingredient_out(i):
    return {
        "_id": str(i["_id"]), "name": i["name"], "displayName": i["displayName"],
        "urduName": i.get("urduName", ""), "category": i["category"],
        "synonyms": i["synonyms"], "isActive": i["isActive"],
    }


@router.get("/ingredients")
def list_ingredients():
    return [ingredient_out(i) for i in get_db().ingredients.find({}).sort("name", 1)]


def word_taken(word):
    """Is this word already used as a name or synonym? Returns that ingredient or None."""
    return get_db().ingredients.find_one({"$or": [{"name": word}, {"synonyms": word}]})


class IngredientBody(BaseModel):
    name: str = ""
    displayName: str = ""
    urduName: str = ""
    category: str = "other"
    synonyms: List[str] = []


@router.post("/ingredients", status_code=201)
def add_ingredient(body: IngredientBody):
    name = clean_word(body.name)
    if not name:
        raise ApiError(400, "Please enter the ingredient name.")
    display_name = body.displayName.strip() or name.capitalize()
    urdu_name = clean_word(body.urduName)
    category = body.category if body.category in CATEGORIES else "other"

    synonyms = []
    for s in ([urdu_name] if urdu_name else []) + [clean_word(x) for x in body.synonyms]:
        if s and s != name and s not in synonyms:
            synonyms.append(s)

    for word in [name] + synonyms:
        taken = word_taken(word)
        if taken:
            raise ApiError(409, f'"{word}" is already used by {taken["displayName"]}.')

    doc = {
        "name": name, "displayName": display_name, "urduName": urdu_name, "category": category,
        "synonyms": synonyms, "isActive": True, "createdAt": now(), "updatedAt": now(),
    }
    doc["_id"] = get_db().ingredients.insert_one(doc).inserted_id

    # If these words were on the "unknown" list, mark them as handled
    get_db().unknownWords.update_many({"word": {"$in": [name] + synonyms}}, {"$set": {"status": "added"}})
    return ingredient_out(doc)


class IngredientUpdate(BaseModel):
    displayName: Optional[str] = None
    urduName: Optional[str] = None
    category: Optional[str] = None
    isActive: Optional[bool] = None


@router.put("/ingredients/{ingredient_id}")
def update_ingredient(ingredient_id: str, body: IngredientUpdate):
    oid = to_object_id(ingredient_id)
    if not oid:
        raise ApiError(400, "Invalid id.")
    db = get_db()

    update = {"updatedAt": now()}
    if body.displayName:
        update["displayName"] = body.displayName.strip()
    if body.urduName is not None:
        update["urduName"] = clean_word(body.urduName)
    if body.category in CATEGORIES:
        update["category"] = body.category
    if body.isActive is not None:
        update["isActive"] = body.isActive

    result = db.ingredients.update_one({"_id": oid}, {"$set": update})
    if result.matched_count == 0:
        raise ApiError(404, "Ingredient not found.")

    # Recipes keep a copy of the name, so update it there too
    if "displayName" in update:
        db.recipes.update_many(
            {"ingredients.ingredientId": oid},
            {"$set": {"ingredients.$.name": update["displayName"]}},
        )
    return {"ok": True}


@router.delete("/ingredients/{ingredient_id}")
def delete_ingredient(ingredient_id: str):
    oid = to_object_id(ingredient_id)
    if not oid:
        raise ApiError(400, "Invalid id.")
    db = get_db()

    # Safety rule: never delete an ingredient that a recipe still uses
    used = db.recipes.count_documents({"ingredients.ingredientId": oid})
    if used:
        raise ApiError(409, f"Used in {used} recipe(s). Remove it from those recipes first, or hide it instead.")
    db.ingredients.delete_one({"_id": oid})
    return {"ok": True}


# ---------- Synonyms ----------
class SynonymBody(BaseModel):
    word: str = ""


@router.post("/ingredients/{ingredient_id}/synonyms", status_code=201)
def add_synonym(ingredient_id: str, body: SynonymBody):
    oid = to_object_id(ingredient_id)
    word = clean_word(body.word)
    if not oid or not word:
        raise ApiError(400, "Please type a word.")

    taken = word_taken(word)
    if taken:
        raise ApiError(409, f'"{word}" already means {taken["displayName"]}.')

    db = get_db()
    result = db.ingredients.update_one({"_id": oid}, {"$addToSet": {"synonyms": word}, "$set": {"updatedAt": now()}})
    if result.matched_count == 0:
        raise ApiError(404, "Ingredient not found.")

    db.unknownWords.update_one({"word": word}, {"$set": {"status": "added"}})
    return {"ok": True}


@router.delete("/ingredients/{ingredient_id}/synonyms/{word}")
def remove_synonym(ingredient_id: str, word: str):
    oid = to_object_id(ingredient_id)
    if not oid:
        raise ApiError(400, "Invalid id.")
    get_db().ingredients.update_one({"_id": oid}, {"$pull": {"synonyms": word}, "$set": {"updatedAt": now()}})
    return {"ok": True}


# ---------- Recipes ----------
def average_rating(r):
    return round(r["ratingTotal"] / r["ratingCount"], 1) if r.get("ratingCount") else None


@router.get("/recipes")
def list_recipes():
    recipes = get_db().recipes.find(
        {}, {"name": 1, "slug": 1, "ingredients": 1, "totalPoints": 1, "isPublished": 1, "ratingTotal": 1, "ratingCount": 1}
    ).sort("name", 1)
    return [
        {"id": str(r["_id"]), "name": r["name"], "slug": r["slug"], "ingredientCount": len(r["ingredients"]),
         "totalPoints": r["totalPoints"], "isPublished": r["isPublished"], "averageRating": average_rating(r)}
        for r in recipes
    ]


@router.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: str):
    oid = to_object_id(recipe_id)
    recipe = get_db().recipes.find_one({"_id": oid}) if oid else None
    if not recipe:
        raise ApiError(404, "Recipe not found.")
    return {
        "_id": str(recipe["_id"]), "name": recipe["name"], "slug": recipe["slug"],
        "description": recipe.get("description", ""), "imageUrl": recipe.get("imageUrl", ""),
        "timeMinutes": recipe["timeMinutes"], "mealType": recipe.get("mealType", ""),
        "steps": recipe["steps"], "totalPoints": recipe["totalPoints"], "isPublished": recipe["isPublished"],
        "ingredients": [{**i, "ingredientId": str(i["ingredientId"])} for i in recipe["ingredients"]],
    }


class RecipeRow(BaseModel):
    ingredientId: str
    points: int = 1
    isOptional: bool = False


class RecipeBody(BaseModel):
    name: str = ""
    timeMinutes: int = 0
    mealType: str = ""
    description: str = ""
    imageUrl: str = ""
    steps: List[str] = []
    ingredients: List[RecipeRow] = []
    isPublished: bool = True


def read_recipe_form(body: RecipeBody, existing_id=None):
    """Checks and cleans the recipe form. Returns the data to save, or raises ApiError."""
    db = get_db()
    name = body.name.strip()
    steps = [s.strip() for s in body.steps if s.strip()]

    if not 2 <= len(name) <= 80:
        raise ApiError(400, "Recipe name must be 2 to 80 characters.")
    if body.timeMinutes <= 0:
        raise ApiError(400, "Time must be more than 0 minutes.")
    if not steps:
        raise ApiError(400, "Add at least one step.")

    # Look up every chosen ingredient so we can copy its name into the recipe
    ids = [to_object_id(r.ingredientId) for r in body.ingredients]
    found = {str(i["_id"]): i for i in db.ingredients.find({"_id": {"$in": [i for i in ids if i]}})}

    ingredients, seen = [], set()
    for row in body.ingredients:
        ing = found.get(row.ingredientId)
        if not ing or row.ingredientId in seen:
            continue
        if row.points not in (1, 2, 3):
            raise ApiError(400, f'Points for {ing["displayName"]} must be 3, 2 or 1.')
        seen.add(row.ingredientId)
        ingredients.append({"ingredientId": ing["_id"], "name": ing["displayName"], "points": row.points, "isOptional": row.isOptional})

    total = calc_total_points(ingredients)
    if not ingredients or total == 0:
        raise ApiError(400, "Add at least one ingredient that is not optional.")

    # Make a unique slug: egg-fried-rice, egg-fried-rice-2, ...
    base = slugify(name)
    slug, n = base, 2
    while True:
        query = {"slug": slug}
        if existing_id:
            query["_id"] = {"$ne": existing_id}
        if not db.recipes.find_one(query):
            break
        slug, n = f"{base}-{n}", n + 1

    data = {
        "name": name, "slug": slug, "timeMinutes": body.timeMinutes, "steps": steps,
        "ingredients": ingredients, "totalPoints": total,
        "description": body.description.strip(), "imageUrl": body.imageUrl.strip(),
        "isPublished": body.isPublished,
    }
    if body.mealType in MEAL_TYPES:
        data["mealType"] = body.mealType
    return data


@router.post("/recipes", status_code=201)
def add_recipe(body: RecipeBody, admin=Depends(require_admin)):
    data = read_recipe_form(body)
    data.update({"ratingTotal": 0, "ratingCount": 0, "createdBy": admin["_id"], "createdAt": now(), "updatedAt": now()})
    result = get_db().recipes.insert_one(data)
    return {"id": str(result.inserted_id), "slug": data["slug"]}


@router.put("/recipes/{recipe_id}")
def update_recipe(recipe_id: str, body: RecipeBody):
    oid = to_object_id(recipe_id)
    if not oid:
        raise ApiError(400, "Invalid id.")
    data = read_recipe_form(body, oid)
    data["updatedAt"] = now()

    update = {"$set": data}
    if "mealType" not in data:
        update["$unset"] = {"mealType": ""}
    result = get_db().recipes.update_one({"_id": oid}, update)
    if result.matched_count == 0:
        raise ApiError(404, "Recipe not found.")
    return {"ok": True, "slug": data["slug"]}


class PublishBody(BaseModel):
    isPublished: bool


@router.patch("/recipes/{recipe_id}/publish")
def publish_recipe(recipe_id: str, body: PublishBody):
    """Hide or show a recipe without deleting it."""
    oid = to_object_id(recipe_id)
    if not oid:
        raise ApiError(400, "Invalid id.")
    get_db().recipes.update_one({"_id": oid}, {"$set": {"isPublished": body.isPublished, "updatedAt": now()}})
    return {"ok": True}


@router.delete("/recipes/{recipe_id}")
def delete_recipe(recipe_id: str):
    oid = to_object_id(recipe_id)
    if not oid:
        raise ApiError(400, "Invalid id.")
    db = get_db()
    db.recipes.delete_one({"_id": oid})
    db.users.update_many({}, {"$pull": {"favourites": oid}})  # remove from everyone's favourites
    return {"ok": True}


# ---------- Unknown words ----------
@router.get("/unknown-words")
def unknown_words(status: str = "new"):
    if status not in ("new", "added", "ignored"):
        status = "new"
    words = get_db().unknownWords.find({"status": status}).sort("timesSeen", -1).limit(20)
    return [{"word": w["word"], "timesSeen": w["timesSeen"], "status": w["status"]} for w in words]


class WordStatusBody(BaseModel):
    status: str


@router.patch("/unknown-words/{word}")
def set_word_status(word: str, body: WordStatusBody):
    if body.status not in ("new", "added", "ignored"):
        raise ApiError(400, "Invalid status.")
    get_db().unknownWords.update_one({"word": word}, {"$set": {"status": body.status}})
    return {"ok": True}

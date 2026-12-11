# admin.py
# Admin pages: list recipes, add/edit a recipe with 3/2/1 points, ingredients and synonyms.
# Only users with role "admin" can open them.

from typing import List

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

from algorithm import calc_total_points, clean_word, slugify
from data import CATEGORIES
from database import db, to_id
from web import get_user, page

router = APIRouter(prefix="/admin")

ROWS = 12  # how many ingredient rows the recipe form shows


def is_admin(request):
    user = get_user(request)
    return user is not None and user["role"] == "admin"


def go_login():
    return RedirectResponse("/login?next=/admin", status_code=303)


# ---------------- Recipe list ----------------
@router.get("")
def recipe_list(request: Request):
    if not is_admin(request):
        return go_login()
    recipes = list(db.recipes.find().sort("name", 1))
    return page(request, "admin/recipes.html", {"recipes": recipes})


@router.post("/recipe/{recipe_id}/publish")
def publish(request: Request, recipe_id: str):
    if not is_admin(request):
        return go_login()
    recipe = db.recipes.find_one({"_id": to_id(recipe_id)})
    db.recipes.update_one({"_id": recipe["_id"]}, {"$set": {"isPublished": not recipe["isPublished"]}})
    return RedirectResponse("/admin", status_code=303)


@router.post("/recipe/{recipe_id}/delete")
def delete_recipe(request: Request, recipe_id: str):
    if not is_admin(request):
        return go_login()
    db.recipes.delete_one({"_id": to_id(recipe_id)})
    db.users.update_many({}, {"$pull": {"favourites": to_id(recipe_id)}})  # remove from favourites too
    return RedirectResponse("/admin", status_code=303)


# ---------------- Add / edit recipe ----------------
def recipe_form(request, recipe, error=None):
    # Fill the ingredient rows: the recipe's ingredients first, then empty rows
    rows = [{"id": str(i["ingredientId"]), "points": i["points"], "optional": i["isOptional"]} for i in recipe.get("ingredients", [])]
    while len(rows) < ROWS:
        rows.append({"id": "", "points": 2, "optional": False})
    ingredients = list(db.ingredients.find().sort("displayName", 1))
    return page(request, "admin/recipe_form.html", {"recipe": recipe, "rows": rows, "ingredients": ingredients, "error": error})


@router.get("/recipe/new")
def new_recipe(request: Request):
    if not is_admin(request):
        return go_login()
    return recipe_form(request, {"isPublished": True, "steps": []})


@router.get("/recipe/{recipe_id}")
def edit_recipe(request: Request, recipe_id: str):
    if not is_admin(request):
        return go_login()
    return recipe_form(request, db.recipes.find_one({"_id": to_id(recipe_id)}))


@router.post("/recipe/save")
def save_recipe(
    request: Request,
    recipe_id: str = Form(""),
    name: str = Form(...),
    timeMinutes: int = Form(...),
    mealType: str = Form("lunch"),
    description: str = Form(""),
    steps: str = Form(""),
    imageUrl: str = Form(""),
    row_ingredient: List[str] = Form([]),
    row_points: List[int] = Form([]),
    row_optional: List[str] = Form([]),
):
    if not is_admin(request):
        return go_login()

    # Build the ingredients list from the form rows (skip empty rows and repeats)
    ingredients = []
    for i in range(len(row_ingredient)):
        ing = db.ingredients.find_one({"_id": to_id(row_ingredient[i])})
        if ing and ing["_id"] not in [x["ingredientId"] for x in ingredients]:
            ingredients.append({
                "ingredientId": ing["_id"],
                "name": ing["displayName"],
                "points": row_points[i],
                "isOptional": str(i) in row_optional,
            })

    recipe = {
        "name": name.strip(),
        "slug": slugify(name),
        "description": description.strip(),
        "imageUrl": imageUrl.strip(),
        "timeMinutes": timeMinutes,
        "mealType": mealType,
        "steps": [s.strip() for s in steps.split("\n") if s.strip()],
        "ingredients": ingredients,
        "totalPoints": calc_total_points(ingredients),   # worked out by us, not typed by the admin
    }

    if recipe["totalPoints"] == 0 or not recipe["steps"]:
        recipe["_id"] = to_id(recipe_id)
        return recipe_form(request, recipe, "Add at least one ingredient (not optional) and one step.")

    same_name = db.recipes.find_one({"slug": recipe["slug"]})
    if same_name and str(same_name["_id"]) != recipe_id:
        recipe["_id"] = to_id(recipe_id)
        return recipe_form(request, recipe, "A recipe with this name already exists.")

    if recipe_id:
        db.recipes.update_one({"_id": to_id(recipe_id)}, {"$set": recipe})   # edit
    else:
        recipe["isPublished"] = True
        db.recipes.insert_one(recipe)                                          # new
    return RedirectResponse("/admin", status_code=303)


# ---------------- Ingredients & synonyms ----------------
@router.get("/ingredients")
def ingredient_list(request: Request, error: str = ""):
    if not is_admin(request):
        return go_login()
    ingredients = list(db.ingredients.find().sort("displayName", 1))
    return page(request, "admin/ingredients.html", {"ingredients": ingredients, "categories": CATEGORIES, "error": error})


def word_is_taken(word):
    """A word can only mean ONE ingredient."""
    return db.ingredients.find_one({"$or": [{"name": word}, {"synonyms": word}]}) is not None


@router.post("/ingredients/add")
def add_ingredient(request: Request, name: str = Form(...), urduName: str = Form(""), category: str = Form("other"), synonyms: str = Form("")):
    if not is_admin(request):
        return go_login()
    name = clean_word(name)
    words = [clean_word(w) for w in ([urduName] + synonyms.split(","))]
    words = [w for w in words if w and w != name]

    for word in [name] + words:
        if word_is_taken(word):
            return RedirectResponse(f"/admin/ingredients?error='{word}' is already used", status_code=303)

    db.ingredients.insert_one({
        "name": name, "displayName": name.title(), "urduName": clean_word(urduName),
        "category": category, "synonyms": words,
    })
    return RedirectResponse("/admin/ingredients", status_code=303)


@router.post("/synonym/add")
def add_synonym(request: Request, ingredient_id: str = Form(...), word: str = Form(...)):
    if not is_admin(request):
        return go_login()
    word = clean_word(word)
    if word_is_taken(word):
        return RedirectResponse(f"/admin/ingredients?error='{word}' is already used", status_code=303)
    db.ingredients.update_one({"_id": to_id(ingredient_id)}, {"$addToSet": {"synonyms": word}})
    return RedirectResponse("/admin/ingredients", status_code=303)


@router.post("/synonym/remove")
def remove_synonym(request: Request, ingredient_id: str = Form(...), word: str = Form(...)):
    if not is_admin(request):
        return go_login()
    db.ingredients.update_one({"_id": to_id(ingredient_id)}, {"$pull": {"synonyms": word}})
    return RedirectResponse("/admin/ingredients", status_code=303)

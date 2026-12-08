# load_data.py
# Run:  python load_data.py
# Adds NEW ingredients, synonyms and recipes from app/data.py to the database
# WITHOUT deleting anything. Safe to run again and again (it runs on every deploy):
#   - an ingredient that already exists only gets its missing synonyms added
#   - a recipe that already exists (same slug) is left exactly as it is,
#     so changes the admin made in the admin panel are kept
#   - users, favourites and cooking history are never touched

from datetime import datetime, timezone

from app.algorithm import calc_total_points, slugify
from app.data import INGREDIENTS, RECIPES
from app.db import get_db


def load(db):
    now = datetime.now(timezone.utc)
    added_ingredients = added_synonyms = added_recipes = 0

    # 1. Ingredients
    for name, display, urdu, category, synonyms in INGREDIENTS:
        existing = db.ingredients.find_one({"name": name})
        if not existing:
            # Skip any synonym that another ingredient already uses
            free = [s for s in synonyms if not db.ingredients.find_one({"$or": [{"name": s}, {"synonyms": s}]})]
            db.ingredients.insert_one({
                "name": name, "displayName": display, "urduName": urdu, "category": category,
                "synonyms": free, "isActive": True, "createdAt": now, "updatedAt": now,
            })
            added_ingredients += 1
            continue
        for s in synonyms:
            if s not in existing["synonyms"] and not db.ingredients.find_one({"$or": [{"name": s}, {"synonyms": s}]}):
                db.ingredients.update_one({"_id": existing["_id"]}, {"$addToSet": {"synonyms": s}, "$set": {"updatedAt": now}})
                added_synonyms += 1

    # Map ingredient name -> document (after adding new ones)
    by_name = {i["name"]: i for i in db.ingredients.find({})}

    # The admin who "created" the recipes
    admin = db.users.find_one({"role": "admin"})
    admin_id = admin["_id"] if admin else None

    # 2. Recipes (only ones whose slug is not in the database yet)
    for name, minutes, meal, description, items, steps in RECIPES:
        slug = slugify(name)
        if db.recipes.find_one({"slug": slug}) or admin_id is None:
            continue
        ingredients = []
        for item in items:
            ing = by_name[item[0]]
            ingredients.append({"ingredientId": ing["_id"], "name": ing["displayName"],
                                "points": item[1], "isOptional": len(item) > 2 and item[2]})
        db.recipes.insert_one({
            "name": name, "slug": slug, "description": description, "imageUrl": "",
            "timeMinutes": minutes, "mealType": meal, "steps": steps, "ingredients": ingredients,
            "totalPoints": calc_total_points(ingredients), "ratingTotal": 0, "ratingCount": 0,
            "isPublished": True, "createdBy": admin_id, "createdAt": now, "updatedAt": now,
        })
        added_recipes += 1

    # 3. Words users typed before that we now know
    known = [n for n in by_name] + [s for i in by_name.values() for s in i["synonyms"]]
    db.unknownWords.update_many({"word": {"$in": known}, "status": "new"}, {"$set": {"status": "added"}})

    print(f"Loaded: {added_ingredients} new ingredients, {added_synonyms} new synonyms, {added_recipes} new recipes.")


if __name__ == "__main__":
    load(get_db())

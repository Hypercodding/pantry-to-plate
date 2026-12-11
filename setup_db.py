# setup_db.py
# Run once before starting the app:  python setup_db.py
# 1. Makes the indexes (fast search + no duplicate emails/names)
# 2. Adds the admin and a demo user
# 3. Adds the ingredients and recipes from data.py
# Safe to run again: it only adds what is missing and never deletes anything.

import os

from algorithm import calc_total_points, slugify
from data import INGREDIENTS, RECIPES
from database import db, hash_password

# 1. Indexes
db.users.create_index("email", unique=True)
db.ingredients.create_index("name", unique=True)
db.ingredients.create_index("synonyms")
db.recipes.create_index("slug", unique=True)
db.recipes.create_index("ingredients.ingredientId")

# 2. Users
admin_email = os.getenv("ADMIN_EMAIL", "admin@pantrytoplate.test")
if not db.users.find_one({"email": admin_email}):
    db.users.insert_one({"name": "Admin", "email": admin_email, "role": "admin", "favourites": [],
                         "passwordHash": hash_password(os.getenv("ADMIN_PASSWORD", "admin12345"))})
if not db.users.find_one({"email": "ali@example.com"}):
    db.users.insert_one({"name": "Ali", "email": "ali@example.com", "role": "user", "favourites": [],
                         "passwordHash": hash_password("ali12345")})

# 3. Ingredients (only new ones)
new_ingredients = 0
for name, display_name, urdu_name, category, synonyms in INGREDIENTS:
    if not db.ingredients.find_one({"name": name}):
        db.ingredients.insert_one({"name": name, "displayName": display_name, "urduName": urdu_name,
                                   "category": category, "synonyms": synonyms})
        new_ingredients += 1

# 4. Recipes (only new ones). Each ingredient points to the ingredient's _id.
new_recipes = 0
for name, minutes, meal, description, items, steps in RECIPES:
    if db.recipes.find_one({"slug": slugify(name)}):
        continue
    ingredients = []
    for item in items:
        ing = db.ingredients.find_one({"name": item[0]})
        ingredients.append({"ingredientId": ing["_id"], "name": ing["displayName"],
                            "points": item[1], "isOptional": len(item) > 2})
    db.recipes.insert_one({
        "name": name, "slug": slugify(name), "description": description, "imageUrl": "",
        "timeMinutes": minutes, "mealType": meal, "steps": steps, "ingredients": ingredients,
        "totalPoints": calc_total_points(ingredients), "isPublished": True,
    })
    new_recipes += 1

print(f"Database ready. Added {new_ingredients} ingredients and {new_recipes} recipes.")

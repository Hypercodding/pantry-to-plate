# seed.py
# Run:  python seed.py
# Fills the database with an admin, a demo user, ingredients and recipes.
# WARNING: it deletes the old data in these collections first.

import os
from datetime import datetime, timezone

from dotenv import load_dotenv

from app.algorithm import calc_total_points, slugify
from app.auth import hash_password
from app.db import get_db

load_dotenv()

# (name, displayName, urduName, category, synonyms)
INGREDIENTS = [
    ("egg", "Egg", "anda", "protein", ["anda", "anday", "ande", "eggs"]),
    ("rice", "Rice", "chawal", "grain", ["chawal", "chaawal", "chawel"]),
    ("onion", "Onion", "pyaaz", "vegetable", ["pyaaz", "pyaz", "piyaz", "onions"]),
    ("oil", "Oil", "tel", "oil", ["tel", "cooking oil", "ghee"]),
    ("salt", "Salt", "namak", "spice", ["namak"]),
    ("tomato", "Tomato", "tamatar", "vegetable", ["tamatar", "tomatoes", "timatar"]),
    ("chicken", "Chicken", "murgh", "protein", ["murgh", "murghi", "murgi"]),
    ("yogurt", "Yogurt", "dahi", "dairy", ["dahi", "curd", "yoghurt"]),
    ("masala", "Masala", "masala", "spice", ["garam masala", "mirch masala", "lal mirch", "red chilli"]),
    ("potato", "Potato", "aloo", "vegetable", ["aloo", "alu", "potatoes"]),
    ("cumin", "Cumin", "zeera", "spice", ["zeera", "zira", "jeera"]),
    ("soy sauce", "Soy sauce", "", "other", ["soya sauce"]),
    ("lentils", "Lentils", "daal", "protein", ["daal", "dal", "dhal", "masoor"]),
    ("garlic", "Garlic", "lehsan", "vegetable", ["lehsan", "lehsun", "lahsan"]),
    ("flour", "Flour", "atta", "grain", ["atta", "aata", "maida"]),
    ("lemon", "Lemon", "nimbu", "other", ["nimbu", "nimboo", "lime"]),
    ("green chilli", "Green chilli", "hari mirch", "vegetable", ["hari mirch", "green chili"]),
    ("milk", "Milk", "doodh", "dairy", ["doodh", "dudh"]),
    ("bread", "Bread", "double roti", "grain", ["double roti", "dabal roti", "bread slices"]),
    ("ginger", "Ginger", "adrak", "vegetable", ["adrak"]),
]

# (name, timeMinutes, mealType, description, [(ingredient, points, optional?)], steps)
RECIPES = [
    ("Egg Fried Rice", 20, "dinner", "A quick, filling plate from leftover chawal and a couple of anday.",
     [("rice", 3), ("egg", 3), ("onion", 2), ("oil", 1), ("salt", 1), ("soy sauce", 1, True)],
     ["Boil the rice and let it cool. Leftover rice works best.", "Heat oil and fry the chopped onion until soft.",
      "Push the onion aside, crack in the eggs and scramble them.", "Add the rice and salt. Stir-fry on high heat.", "Serve hot."]),
    ("Anda Fry", 5, "breakfast", "The simplest fried egg, ready in minutes.",
     [("egg", 3), ("oil", 1), ("salt", 1)],
     ["Heat a little oil in a pan.", "Crack the egg in gently.", "Sprinkle salt and cook until the white is set."]),
    ("Zeera Rice", 25, "lunch", "Fragrant cumin rice that goes with any salan.",
     [("rice", 3), ("cumin", 1), ("oil", 1), ("salt", 1)],
     ["Wash and soak the rice for 20 minutes.", "Heat oil and add zeera until it crackles.",
      "Add rice, salt and water (double the rice).", "Cook covered on low heat until the water dries."]),
    ("Omelette", 10, "breakfast", "Soft desi omelette with onion and tomato.",
     [("egg", 3), ("onion", 2), ("tomato", 2), ("salt", 1), ("green chilli", 1, True)],
     ["Beat the eggs with salt.", "Mix in chopped onion and tomato.", "Pour into a hot pan and cook on low heat.", "Fold and serve."]),
    ("Anda Bhurji", 15, "breakfast", "Spicy scrambled eggs, perfect with paratha.",
     [("egg", 3), ("onion", 2), ("tomato", 2), ("oil", 1), ("salt", 1), ("masala", 1)],
     ["Fry chopped onion in oil until soft.", "Add tomato, salt and masala and cook until soft.",
      "Add the eggs and keep stirring until cooked."]),
    ("Tamatar Anda", 15, "breakfast", "Eggs cooked in a quick tomato masala.",
     [("egg", 3), ("tomato", 3), ("onion", 2), ("oil", 1), ("salt", 1)],
     ["Fry onion in oil until light golden.", "Add chopped tomatoes and salt; cook until soft.",
      "Crack the eggs on top, cover and cook for 3 to 4 minutes."]),
    ("Tamatar Chawal", 30, "lunch", "Tangy tomato rice made in one pot.",
     [("rice", 3), ("tomato", 2), ("onion", 2), ("oil", 1), ("salt", 1)],
     ["Soak the rice for 20 minutes.", "Fry onion in oil, then add tomatoes and salt.",
      "Add rice and water, cover and cook on low heat until done."]),
    ("Kachumber Salad", 5, "snack", "Fresh chopped salad, ready in five minutes.",
     [("tomato", 3), ("onion", 2), ("salt", 1), ("lemon", 1, True)],
     ["Chop tomato and onion into small cubes.", "Add salt (and lemon juice if you have it).", "Mix and serve."]),
    ("Aloo Anday ka Salan", 40, "dinner", "Homestyle potato and egg curry.",
     [("potato", 3), ("egg", 3), ("onion", 2), ("tomato", 2), ("oil", 1), ("salt", 1), ("masala", 1)],
     ["Boil the eggs and peel them.", "Fry onion, then add tomato, salt and masala.",
      "Add cubed potatoes and water; cook until soft.", "Add the eggs and simmer for 5 minutes."]),
    ("Chicken Biryani", 60, "lunch", "The classic weekend biryani.",
     [("chicken", 3), ("rice", 3), ("onion", 2), ("yogurt", 2), ("masala", 1)],
     ["Marinate the chicken in yogurt and masala.", "Fry onion until golden and cook the chicken.",
      "Layer half-boiled rice over the chicken.", "Cover and cook on low heat (dum) for 15 minutes."]),
    ("Daal Chawal", 45, "dinner", "Comfort food: simple daal with plain rice.",
     [("lentils", 3), ("rice", 3), ("onion", 2), ("garlic", 1), ("oil", 1), ("salt", 1), ("masala", 1)],
     ["Boil the daal with salt until soft.", "Boil the rice separately.",
      "Fry onion and garlic in oil (tarka) and pour over the daal.", "Serve daal with rice."]),
    ("Aloo Paratha", 30, "breakfast", "Stuffed potato paratha for a big breakfast.",
     [("flour", 3), ("potato", 3), ("oil", 1), ("salt", 1), ("masala", 1)],
     ["Knead the flour into a soft dough.", "Mash boiled potatoes with salt and masala.",
      "Fill the dough with potato and roll it flat.", "Cook on a tawa with a little oil on both sides."]),
    ("Raita", 5, "snack", "Cool yogurt side dish for any rice.",
     [("yogurt", 3), ("onion", 2), ("cumin", 1), ("salt", 1)],
     ["Whisk the yogurt.", "Add chopped onion, salt and a pinch of zeera.", "Mix and keep cold."]),
]


def seed(db):
    now = datetime.now(timezone.utc)

    # 1. Clear old data
    for name in ["users", "ingredients", "recipes", "cookingHistory", "unknownWords"]:
        db[name].delete_many({})

    # 2. Users: one admin and one demo user (Ali)
    admin_email = os.getenv("ADMIN_EMAIL", "admin@pantrytoplate.test").lower()
    admin_password = os.getenv("ADMIN_PASSWORD", "admin12345")
    admin_id = db.users.insert_one({
        "name": "Admin", "email": admin_email, "passwordHash": hash_password(admin_password),
        "role": "admin", "favourites": [], "createdAt": now, "updatedAt": now,
    }).inserted_id
    db.users.insert_one({
        "name": "Ali", "email": "ali@example.com", "passwordHash": hash_password("ali12345"),
        "role": "user", "favourites": [], "createdAt": now, "updatedAt": now,
    })

    # 3. Ingredients
    by_name = {}
    for name, display, urdu, category, synonyms in INGREDIENTS:
        doc = {"name": name, "displayName": display, "urduName": urdu, "category": category,
               "synonyms": synonyms, "isActive": True, "createdAt": now, "updatedAt": now}
        doc["_id"] = db.ingredients.insert_one(doc).inserted_id
        by_name[name] = doc

    # 4. Recipes (each ingredient points to the ingredient's _id)
    for name, minutes, meal, description, items, steps in RECIPES:
        ingredients = []
        for item in items:
            ing = by_name[item[0]]
            ingredients.append({"ingredientId": ing["_id"], "name": ing["displayName"],
                                "points": item[1], "isOptional": len(item) > 2 and item[2]})
        db.recipes.insert_one({
            "name": name, "slug": slugify(name), "description": description, "imageUrl": "",
            "timeMinutes": minutes, "mealType": meal, "steps": steps, "ingredients": ingredients,
            "totalPoints": calc_total_points(ingredients), "ratingTotal": 0, "ratingCount": 0,
            "isPublished": True, "createdBy": admin_id, "createdAt": now, "updatedAt": now,
        })

    print(f"Seeded: 2 users, {len(INGREDIENTS)} ingredients, {len(RECIPES)} recipes.")
    print(f"Admin login: {admin_email} / {admin_password}")
    print("Demo user login: ali@example.com / ali12345")


if __name__ == "__main__":
    import sys
    database = get_db()
    # "python seed.py --if-empty" only seeds a brand-new database (used when deploying)
    if "--if-empty" in sys.argv and database.recipes.count_documents({}) > 0:
        print("Database already has recipes - skipping seed.")
    else:
        seed(database)

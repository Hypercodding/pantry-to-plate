# setup_db.py
# Run once:  python setup_db.py
# Creates the 5 collections with validation rules and indexes.
# Safe to run again: existing collections just get their rules updated.

from app.db import get_db

VALIDATORS = {
    "users": {
        "bsonType": "object",
        "required": ["name", "email", "passwordHash", "role", "favourites", "createdAt", "updatedAt"],
        "properties": {
            "name": {"bsonType": "string", "minLength": 2, "maxLength": 50},
            "email": {"bsonType": "string"},
            "passwordHash": {"bsonType": "string"},
            "role": {"enum": ["user", "admin"]},
            "favourites": {"bsonType": "array", "items": {"bsonType": "objectId"}},
            "createdAt": {"bsonType": "date"},
            "updatedAt": {"bsonType": "date"},
            "lastLoginAt": {"bsonType": "date"},
        },
    },
    "ingredients": {
        "bsonType": "object",
        "required": ["name", "displayName", "category", "synonyms", "isActive", "createdAt", "updatedAt"],
        "properties": {
            "name": {"bsonType": "string"},
            "displayName": {"bsonType": "string"},
            "urduName": {"bsonType": "string"},
            "category": {"enum": ["grain", "protein", "vegetable", "dairy", "spice", "oil", "fruit", "other"]},
            "synonyms": {"bsonType": "array", "items": {"bsonType": "string"}},
            "isActive": {"bsonType": "bool"},
            "createdAt": {"bsonType": "date"},
            "updatedAt": {"bsonType": "date"},
        },
    },
    "recipes": {
        "bsonType": "object",
        "required": ["name", "slug", "timeMinutes", "steps", "ingredients", "totalPoints",
                     "ratingTotal", "ratingCount", "isPublished", "createdBy", "createdAt", "updatedAt"],
        "properties": {
            "name": {"bsonType": "string", "minLength": 2, "maxLength": 80},
            "slug": {"bsonType": "string"},
            "description": {"bsonType": "string"},
            "imageUrl": {"bsonType": "string"},
            "timeMinutes": {"bsonType": "int", "minimum": 1},
            "mealType": {"enum": ["breakfast", "lunch", "dinner", "snack"]},
            "steps": {"bsonType": "array", "minItems": 1, "items": {"bsonType": "string"}},
            "ingredients": {
                "bsonType": "array",
                "minItems": 1,
                "items": {
                    "bsonType": "object",
                    "required": ["ingredientId", "name", "points", "isOptional"],
                    "properties": {
                        "ingredientId": {"bsonType": "objectId"},
                        "name": {"bsonType": "string"},
                        "points": {"enum": [1, 2, 3]},
                        "isOptional": {"bsonType": "bool"},
                    },
                },
            },
            "totalPoints": {"bsonType": "int", "minimum": 1},
            "ratingTotal": {"bsonType": "int", "minimum": 0},
            "ratingCount": {"bsonType": "int", "minimum": 0},
            "isPublished": {"bsonType": "bool"},
            "createdBy": {"bsonType": "objectId"},
            "createdAt": {"bsonType": "date"},
            "updatedAt": {"bsonType": "date"},
        },
    },
    "cookingHistory": {
        "bsonType": "object",
        "required": ["userId", "recipeId", "recipeName", "cookedAt"],
        "properties": {
            "userId": {"bsonType": "objectId"},
            "recipeId": {"bsonType": "objectId"},
            "recipeName": {"bsonType": "string"},
            "rating": {"bsonType": ["int", "null"], "minimum": 1, "maximum": 5},
            "cookedAt": {"bsonType": "date"},
        },
    },
    "unknownWords": {
        "bsonType": "object",
        "required": ["word", "timesSeen", "status", "firstSeenAt", "lastSeenAt"],
        "properties": {
            "word": {"bsonType": "string"},
            "timesSeen": {"bsonType": "int", "minimum": 1},
            "status": {"enum": ["new", "added", "ignored"]},
            "firstSeenAt": {"bsonType": "date"},
            "lastSeenAt": {"bsonType": "date"},
        },
    },
}

# (collection, index keys, unique?)  - same as the database design doc
INDEXES = [
    ("users", [("email", 1)], True),
    ("ingredients", [("name", 1)], True),
    ("ingredients", [("synonyms", 1)], False),
    ("recipes", [("slug", 1)], True),
    ("recipes", [("ingredients.ingredientId", 1)], False),
    ("recipes", [("isPublished", 1), ("name", 1)], False),
    ("cookingHistory", [("userId", 1), ("cookedAt", -1)], False),
    ("cookingHistory", [("recipeId", 1)], False),
    ("unknownWords", [("word", 1)], True),
    ("unknownWords", [("status", 1), ("timesSeen", -1)], False),
]


def setup(db):
    existing = db.list_collection_names()
    for name, schema in VALIDATORS.items():
        validator = {"$jsonSchema": schema}
        if name in existing:
            db.command("collMod", name, validator=validator)
            print("Updated rules for", name)
        else:
            db.create_collection(name, validator=validator)
            print("Created collection", name)

    for collection, keys, unique in INDEXES:
        db[collection].create_index(keys, unique=unique)
    print("Indexes ready. Database setup finished.")


if __name__ == "__main__":
    setup(get_db())

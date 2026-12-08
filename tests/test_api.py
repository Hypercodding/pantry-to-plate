# Tests for the API routes, using mongomock (a fake MongoDB that lives in memory).
# No real MongoDB server is needed.  Run: pytest
# Note: mongomock does not check the $jsonSchema validators; a real MongoDB does.

import mongomock
import pytest
from fastapi.testclient import TestClient

import load_data
import seed
from app.data import INGREDIENTS, RECIPES
from app import db as db_module
from main import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")  # test the no-AI path
    fake_db = mongomock.MongoClient()["pantry_test"]
    db_module.set_db(fake_db)
    seed.seed(fake_db)
    return TestClient(app)


def login(client, email, password):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": "Bearer " + res.json()["token"]}


def ids_for(client, words):
    res = client.post("/api/pantry/match", json={"words": words})
    assert res.status_code == 200, res.text
    return res.json()


def test_home_page_is_served(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "Pantry to Plate" in res.text


def test_read_text_without_ai(client):
    res = client.post("/api/pantry/read", data={"text": "2 anday, thore chawal, aadha pyaaz, tel aur namak"})
    assert res.status_code == 200
    assert res.json()["words"] == ["anday", "chawal", "pyaaz", "tel", "namak"]


def test_photo_without_ai_says_resting(client):
    res = client.post("/api/pantry/read", files={"photo": ("fridge.jpg", b"fake", "image/jpeg")})
    assert res.status_code == 503
    assert res.json()["error"] == "ai_resting"


def test_match_uses_synonyms_and_saves_unknown_words(client):
    data = ids_for(client, ["anday", "chawal", "saunf"])
    assert [m["name"] for m in data["matched"]] == ["egg", "rice"]
    assert data["unknown"] == ["saunf"]
    ids_for(client, ["saunf"])
    assert db_module.get_db().unknownWords.find_one({"word": "saunf"})["timesSeen"] == 2


def test_search_gives_proposal_scores_and_tomato_tip(client):
    data = ids_for(client, ["anda", "chawal", "pyaaz", "tel", "namak"])
    ids = [m["id"] for m in data["matched"]]
    res = client.post("/api/recipes/search", json={"ingredientIds": ids})
    assert res.status_code == 200
    body = res.json()
    scores = {c["name"]: c["score"] for g in body["groups"].values() for c in g}
    assert scores["Egg Fried Rice"] == 100
    assert scores["Omelette"] == 75
    assert scores["Chicken Biryani"] == 45
    assert body["tip"]["item"] == "Tomato"
    assert body["tip"]["count"] == 4


def test_recipe_detail_and_wizard_fallback(client):
    res = client.get("/api/recipes/egg-fried-rice")
    assert res.status_code == 200
    assert res.json()["recipe"]["totalPoints"] == 10
    ask = client.post("/api/recipes/egg-fried-rice/ask", json={"question": "Soy sauce nahi hai, kya use karoon?"})
    assert ask.status_code == 200
    assert "sirka" in ask.json()["answer"]
    assert client.get("/api/recipes/does-not-exist").status_code == 404


def test_guest_cannot_save(client):
    assert client.post("/api/me/favourites", json={"recipeId": "x"}).status_code == 401


def test_signup_favourite_cook_and_kitchen(client):
    res = client.post("/api/auth/signup", json={"name": "Sara", "email": "sara@example.com", "password": "secret123"})
    assert res.status_code == 201
    headers = {"Authorization": "Bearer " + res.json()["token"]}
    assert client.post("/api/auth/signup", json={"name": "Sara", "email": "SARA@example.com", "password": "secret123"}).status_code == 409

    recipe_id = client.get("/api/recipes/egg-fried-rice").json()["recipe"]["id"]
    assert client.post("/api/me/favourites", json={"recipeId": recipe_id}, headers=headers).status_code == 200
    assert client.post("/api/me/favourites", json={"recipeId": recipe_id}, headers=headers).status_code == 200  # no duplicate
    assert client.post("/api/me/cooked", json={"recipeId": recipe_id, "rating": 5}, headers=headers).status_code == 201

    kitchen = client.get("/api/me/kitchen", headers=headers).json()
    assert kitchen["stats"] == {"favourites": 1, "cooked": 1}
    assert kitchen["history"][0]["rating"] == 5
    assert kitchen["basedOn"] == "Egg Fried Rice"
    assert len(kitchen["similar"]) > 0

    detail = client.get("/api/recipes/egg-fried-rice", headers=headers).json()
    assert detail["isFavourite"] is True
    assert detail["recipe"]["averageRating"] == 5

    assert client.delete(f"/api/me/favourites/{recipe_id}", headers=headers).status_code == 200
    assert client.get("/api/me/kitchen", headers=headers).json()["stats"]["favourites"] == 0


def test_wrong_password(client):
    res = client.post("/api/auth/login", json={"email": "ali@example.com", "password": "nope"})
    assert res.status_code == 401


def test_normal_user_is_not_admin(client):
    headers = login(client, "ali@example.com", "ali12345")
    assert client.get("/api/admin/stats", headers=headers).status_code == 403


def test_admin_ingredient_synonym_and_recipe_flow(client):
    headers = login(client, "admin@pantrytoplate.test", "admin12345")
    stats = client.get("/api/admin/stats", headers=headers).json()
    assert stats["recipes"] == len(RECIPES) and stats["ingredients"] == len(INGREDIENTS)

    # A user types "saunf", admin adds fennel with that synonym
    ids_for(client, ["saunf"])
    assert client.get("/api/admin/unknown-words", headers=headers).json()[0]["word"] == "saunf"
    res = client.post("/api/admin/ingredients", json={"name": "fennel", "urduName": "saunf", "category": "spice"}, headers=headers)
    assert res.status_code == 201, res.text
    fennel_id = res.json()["_id"]
    assert client.get("/api/admin/unknown-words", headers=headers).json() == []
    assert ids_for(client, ["saunf"])["matched"][0]["name"] == "fennel"

    # Same word can't mean two things
    res = client.post(f"/api/admin/ingredients/{fennel_id}/synonyms", json={"word": "anda"}, headers=headers)
    assert res.status_code == 409

    # Add a recipe with points; total is worked out by the server
    egg = ids_for(client, ["egg"])["matched"][0]["id"]
    res = client.post("/api/admin/recipes", headers=headers, json={
        "name": "Saunf Anda", "timeMinutes": 10, "steps": ["Mix", "Cook"],
        "ingredients": [{"ingredientId": egg, "points": 3}, {"ingredientId": fennel_id, "points": 1}],
    })
    assert res.status_code == 201, res.text
    new_id = res.json()["id"]
    assert client.get(f"/api/admin/recipes/{new_id}", headers=headers).json()["totalPoints"] == 4

    # Bad points are refused
    res = client.post("/api/admin/recipes", headers=headers, json={
        "name": "Bad", "timeMinutes": 10, "steps": ["x"], "ingredients": [{"ingredientId": egg, "points": 5}]})
    assert res.status_code == 400

    # Can't delete an ingredient a recipe uses
    assert client.delete(f"/api/admin/ingredients/{fennel_id}", headers=headers).status_code == 409

    # Hide, then delete the recipe
    assert client.patch(f"/api/admin/recipes/{new_id}/publish", json={"isPublished": False}, headers=headers).status_code == 200
    assert client.get("/api/recipes/saunf-anda").status_code == 404
    assert client.delete(f"/api/admin/recipes/{new_id}", headers=headers).status_code == 200
    assert client.delete(f"/api/admin/ingredients/{fennel_id}", headers=headers).status_code == 200


def test_load_data_adds_new_items_and_keeps_old_ones(client):
    db = db_module.get_db()
    # Pretend the live database is older: remove one recipe and one ingredient's synonym,
    # and let the admin edit a recipe by hand
    db.recipes.delete_one({"slug": "fruit-chaat"})
    db.ingredients.update_one({"name": "egg"}, {"$pull": {"synonyms": "ande"}})
    db.recipes.update_one({"slug": "omelette"}, {"$set": {"description": "Admin's own words"}})
    db.unknownWords.insert_one({"word": "kheera", "timesSeen": 3, "status": "new"})

    load_data.load(db)
    load_data.load(db)  # running twice must not create duplicates

    assert db.recipes.count_documents({"slug": "fruit-chaat"}) == 1
    assert db.recipes.count_documents({}) == len(RECIPES)
    assert "ande" in db.ingredients.find_one({"name": "egg"})["synonyms"]
    assert db.recipes.find_one({"slug": "omelette"})["description"] == "Admin's own words"
    assert db.unknownWords.find_one({"word": "kheera"})["status"] == "added"


def test_photo_words_from_screenshot_now_match(client):
    words = ["lemon", "yogurt", "cucumber", "strawberry", "grape", "bell pepper", "carrot", "pear", "apple"]
    data = ids_for(client, words)
    assert data["unknown"] == []

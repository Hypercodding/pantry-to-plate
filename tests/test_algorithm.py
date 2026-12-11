# Tests for our algorithm.  Run:  python -m pytest
import random

from algorithm import (build_lookup, calc_total_points, clean_words, group_results, merge_sort,
                       normalize, score_recipe, shopping_tip)
from data import INGREDIENTS, RECIPES


def recipe(name, items):
    ingredients = [{"ingredientId": i[0], "name": i[0].title(), "points": i[1], "isOptional": len(i) > 2} for i in items]
    return {"name": name, "ingredients": ingredients, "totalPoints": calc_total_points(ingredients)}


EGG_FRIED_RICE = recipe("Egg Fried Rice", [("rice", 3), ("egg", 3), ("onion", 2), ("oil", 1), ("salt", 1), ("soy", 1, True)])
OMELETTE = recipe("Omelette", [("egg", 3), ("onion", 2), ("tomato", 2), ("salt", 1)])
BIRYANI = recipe("Chicken Biryani", [("chicken", 3), ("rice", 3), ("onion", 2), ("yogurt", 2), ("masala", 1)])
ALI_HAS = {"egg", "rice", "onion", "oil", "salt"}


def test_clean_words():
    assert clean_words("2 anday, thore chawal, aadha pyaaz, tel aur namak") == ["anday", "chawal", "pyaaz", "tel", "namak"]


def test_scores_from_the_proposal():
    assert score_recipe(EGG_FRIED_RICE, ALI_HAS)["score"] == 100
    assert score_recipe(OMELETTE, ALI_HAS)["score"] == 75
    assert score_recipe(BIRYANI, ALI_HAS)["score"] == 45


def test_groups():
    scored, groups = group_results([BIRYANI, OMELETTE, EGG_FRIED_RICE], ALI_HAS)
    assert [r["recipe"]["name"] for r in groups["abhi"]] == ["Egg Fried Rice"]
    assert [r["recipe"]["name"] for r in groups["thora"]] == ["Omelette"]
    assert [r["recipe"]["name"] for r in groups["chahiye"]] == ["Chicken Biryani"]


def test_greedy_shopping_tip():
    salad = recipe("Kachumber", [("tomato", 3), ("onion", 2), ("salt", 1)])
    scored, _ = group_results([OMELETTE, salad, EGG_FRIED_RICE], ALI_HAS)
    assert shopping_tip(scored)["item"] == "Tomato"


def test_data_file():
    names = {i[0] for i in INGREDIENTS}
    words = [w for i in INGREDIENTS for w in [i[0]] + i[4]]
    assert len(words) == len(set(words)), "a word means two ingredients"
    for r in RECIPES:
        for item in r[4]:
            assert item[0] in names and item[1] in (1, 2, 3)


def test_hash_map_lookup():
    egg = {"name": "egg", "synonyms": ["anda", "anday", "eggs"]}
    rice = {"name": "rice", "synonyms": ["chawal"]}
    lookup = build_lookup([egg, rice])
    matched, unknown = normalize(["Anda", "EGG", "Eggs", "chawal", "saunf"], lookup)
    assert [m["ingredient"]["name"] for m in matched] == ["egg", "rice"]   # egg only once
    assert unknown == ["saunf"]


def test_merge_sort():
    scored, _ = group_results([BIRYANI, OMELETTE, EGG_FRIED_RICE], ALI_HAS)
    assert [r["score"] for r in scored] == [100, 75, 45]
    # Same result as Python's own sort, on 200 random recipes
    rows = [{"score": random.randint(0, 100), "missing": ["x"] * random.randint(0, 4),
             "recipe": {"name": "R%d" % i}} for i in range(200)]
    expected = sorted(rows, key=lambda r: (-r["score"], len(r["missing"]), r["recipe"]["name"]))
    assert merge_sort(rows) == expected

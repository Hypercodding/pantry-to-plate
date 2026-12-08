# Tests for our own algorithm (no database needed).  Run: pytest

from app.algorithm import calc_total_points, clean_words, group_results, score_recipe, shopping_tip, slugify


def recipe(name, items):
    """Small helper: items = [(ingredient_id, points, optional?)]"""
    ingredients = [{"ingredientId": i[0], "name": i[0].title(), "points": i[1], "isOptional": len(i) > 2} for i in items]
    return {"name": name, "ingredients": ingredients, "totalPoints": calc_total_points(ingredients)}


EGG_FRIED_RICE = recipe("Egg Fried Rice", [("rice", 3), ("egg", 3), ("onion", 2), ("oil", 1), ("salt", 1), ("soy", 1, True)])
OMELETTE = recipe("Omelette", [("egg", 3), ("onion", 2), ("tomato", 2), ("salt", 1)])
BIRYANI = recipe("Chicken Biryani", [("chicken", 3), ("rice", 3), ("onion", 2), ("yogurt", 2), ("masala", 1)])
ALI_HAS = {"egg", "rice", "onion", "oil", "salt"}


def test_clean_words_handles_roman_urdu_and_amounts():
    assert clean_words("2 anday, thore chawal, aadha pyaaz, tel aur namak") == ["anday", "chawal", "pyaaz", "tel", "namak"]


def test_clean_words_removes_duplicates_and_empties():
    assert clean_words("anda, , ANDA,\n3 kg aloo") == ["anda", "aloo"]


def test_slugify():
    assert slugify("Aloo Anday ka Salan") == "aloo-anday-ka-salan"


def test_optional_items_are_not_counted():
    assert EGG_FRIED_RICE["totalPoints"] == 10


def test_scores_match_the_proposal():
    assert score_recipe(EGG_FRIED_RICE, ALI_HAS)["score"] == 100
    assert score_recipe(OMELETTE, ALI_HAS)["score"] == 75      # 6 / 8
    assert score_recipe(BIRYANI, ALI_HAS)["score"] == 45       # 5 / 11


def test_groups_and_order():
    scored, groups = group_results([BIRYANI, OMELETTE, EGG_FRIED_RICE], ALI_HAS)
    assert [r["recipe"]["name"] for r in scored] == ["Egg Fried Rice", "Omelette", "Chicken Biryani"]
    assert [r["recipe"]["name"] for r in groups["abhi"]] == ["Egg Fried Rice"]
    assert [r["recipe"]["name"] for r in groups["thora"]] == ["Omelette"]
    assert [r["recipe"]["name"] for r in groups["chahiye"]] == ["Chicken Biryani"]


def test_greedy_tip_picks_item_that_completes_most_recipes():
    salad = recipe("Kachumber", [("tomato", 3), ("onion", 2), ("salt", 1)])
    zeera = recipe("Zeera Rice", [("rice", 3), ("cumin", 1), ("oil", 1), ("salt", 1)])
    scored, _ = group_results([OMELETTE, salad, zeera, EGG_FRIED_RICE], ALI_HAS)
    tip = shopping_tip(scored)
    assert tip["item"] == "Tomato"
    assert tip["count"] == 2
    assert sorted(tip["recipes"]) == ["Kachumber", "Omelette"]


def test_no_tip_when_nothing_is_one_item_away():
    scored, _ = group_results([EGG_FRIED_RICE, BIRYANI], ALI_HAS)
    assert shopping_tip(scored) is None


def test_data_file_is_consistent():
    """Every recipe ingredient exists, points are 3/2/1, and no word means two ingredients."""
    from app.data import INGREDIENTS, RECIPES
    names = {i[0] for i in INGREDIENTS}
    seen = {}
    for name, _, _, _, synonyms in INGREDIENTS:
        for word in [name] + synonyms:
            assert word not in seen, f"'{word}' used by both {seen.get(word)} and {name}"
            seen[word] = name
    slugs = set()
    for name, minutes, meal, _, items, steps in RECIPES:
        assert slugify(name) not in slugs, name
        slugs.add(slugify(name))
        assert minutes > 0 and steps and meal in ("breakfast", "lunch", "dinner", "snack")
        for item in items:
            assert item[0] in names, f"{name}: unknown ingredient {item[0]}"
            assert item[1] in (1, 2, 3)
        assert calc_total_points([{"points": i[1], "isOptional": len(i) > 2} for i in items]) > 0

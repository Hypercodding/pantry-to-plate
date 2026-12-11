# algorithm.py
# Our own algorithm. MongoDB only stores the data; all decisions are made here:
#   1. clean_words()    -> turns "2 anday, thore chawal" into ["anday", "chawal"]
#   2. score_recipe()   -> gives each recipe a score out of 100 using 3/2/1 points
#   3. group_results()  -> sorts recipes and puts them in the 3 groups
#   4. shopping_tip()   -> GREEDY: which ONE item completes the most recipes
# Nothing in this file talks to the database, so it is easy to test.

import re

# A score at or above this (but below 100) goes into "Bas Thora Sa Baqi".
# The team can change this number.
ALMOST_THERE = 60

# Words about amounts, not about the food itself. We remove them.
AMOUNT_WORDS = {
    "thora", "thore", "thori", "thoda", "thode", "thodi", "aadha", "aadhi", "adha", "adhi", "half",
    "kuch", "some", "little", "few", "a", "an", "the", "bhi", "aur", "and", "ka", "ki", "ke",
    "kg", "kilo", "g", "gram", "grams", "ml", "liter", "litre", "packet", "packets", "pack",
    "piece", "pieces", "cup", "cups", "tbsp", "tsp", "spoon", "spoons", "dozen", "bottle",
    "one", "two", "three", "four", "five", "ek", "do", "teen", "char", "paanch",
}


def clean_word(text):
    """'  2 Anday ' -> 'anday'. Returns '' if nothing useful is left."""
    text = re.sub(r"[^a-z\s-]", " ", str(text or "").lower())  # drop numbers and symbols
    parts = [w for w in text.split() if w not in AMOUNT_WORDS]
    return " ".join(parts).strip()


def clean_words(text):
    """Splits typed text into separate ingredient words (works without AI).
    '2 anday, thore chawal aur aadha pyaaz' -> ['anday', 'chawal', 'pyaaz']"""
    pieces = re.split(r",|\n|;|/|&|\+|\band\b|\baur\b", str(text or "").lower())
    words = []
    for piece in pieces:
        word = clean_word(piece)
        if len(word) > 1 and word not in words:  # skip empty and duplicate words
            words.append(word)
    return words


def slugify(text):
    """'Egg Fried Rice' -> 'egg-fried-rice'"""
    text = re.sub(r"[^a-z0-9\s-]", "", str(text or "").lower().strip())
    text = re.sub(r"\s+", "-", text)
    return re.sub(r"-+", "-", text)


def calc_total_points(ingredients):
    """Adds up the points of all ingredients that are NOT optional."""
    return sum(int(item["points"]) for item in ingredients if not item.get("isOptional"))


def score_recipe(recipe, have_ids):
    """Score = (points the user has / total points of the recipe) x 100
    have_ids: a set of ingredient ids (as strings) that the user has."""
    got_points = 0
    have, missing = [], []

    for item in recipe["ingredients"]:
        if item.get("isOptional"):
            continue  # optional items don't count
        if str(item["ingredientId"]) in have_ids:
            got_points += item["points"]
            have.append(item["name"])
        else:
            missing.append(item["name"])

    total = recipe.get("totalPoints") or calc_total_points(recipe["ingredients"])
    score = round(got_points / total * 100) if total > 0 else 0
    return {"score": score, "gotPoints": got_points, "totalPoints": total, "have": have, "missing": missing}


def group_for(score):
    """Which of the 3 groups a score belongs to."""
    if score == 100:
        return "abhi"      # Abhi Banayein
    if score >= ALMOST_THERE:
        return "thora"     # Bas Thora Sa Baqi
    return "chahiye"       # Kuch Cheezein Chahiye


def group_results(recipes, have_ids):
    """Scores every recipe, drops 0%, sorts best first and splits into 3 groups."""
    scored = []
    for recipe in recipes:
        result = score_recipe(recipe, have_ids)
        if result["score"] > 0:
            result["recipe"] = recipe
            scored.append(result)

    # Highest score first; if equal, fewer missing items first; then by name
    scored.sort(key=lambda r: (-r["score"], len(r["missing"]), r["recipe"]["name"]))

    groups = {"abhi": [], "thora": [], "chahiye": []}
    for r in scored:
        groups[group_for(r["score"])].append(r)
    return scored, groups


def shopping_tip(scored):
    """GREEDY shopping tip.
    For every recipe that is missing exactly ONE item, count that item.
    The item with the highest count completes the most recipes."""
    count = {}
    for r in scored:
        if r["score"] < 100 and len(r["missing"]) == 1:
            item = r["missing"][0]
            count[item] = count.get(item, 0) + 1

    if not count:
        return None

    best_item = max(count, key=count.get)  # the item with the biggest count
    unlocks = [r["recipe"]["name"] for r in scored if r["missing"] == [best_item]]
    return {"item": best_item, "count": count[best_item], "recipes": unlocks}

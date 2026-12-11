# algorithm.py
# Our own algorithms. MongoDB only stores the data; all decisions are made here:
#   1. HASH MAP LOOKUP  build_lookup() + normalize()  -> "anda", "Eggs", "EGG" all become egg
#   2. WEIGHTED SCORING score_recipe()                -> score out of 100 using 3/2/1 points
#   3. MERGE SORT       merge_sort()                  -> highest scoring recipes first
#   4. GREEDY           shopping_tip()                -> which ONE item completes the most recipes
# Helpers: clean_words() cleans typed text, group_results() puts recipes in the 3 groups.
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


# ---------------- 1. HASH MAP LOOKUP (string normalization) ----------------

def build_lookup(ingredients):
    """Makes a dictionary (hash map): every name and synonym -> its ingredient.
    {"egg": Egg, "anda": Egg, "anday": Egg, "eggs": Egg, "chawal": Rice, ...}"""
    lookup = {}
    for ingredient in ingredients:
        lookup[ingredient["name"]] = ingredient
        for word in ingredient.get("synonyms", []):
            lookup[word] = ingredient
    return lookup


def normalize(words, lookup):
    """Turns each word into its standard ingredient with ONE dictionary lookup.
    "Anda" and "EGG" are lowercased first, so both find "egg".
    Returns (matched, unknown)."""
    matched, unknown = [], []
    for word in words:
        ingredient = lookup.get(word.lower().strip())   # hash map lookup: very fast
        if ingredient is None:
            unknown.append(word)
        elif ingredient not in [m["ingredient"] for m in matched]:
            matched.append({"word": word, "ingredient": ingredient})
    return matched, unknown


def slugify(text):
    """'Egg Fried Rice' -> 'egg-fried-rice'"""
    text = re.sub(r"[^a-z0-9\s-]", "", str(text or "").lower().strip())
    text = re.sub(r"\s+", "-", text)
    return re.sub(r"-+", "-", text)


def calc_total_points(ingredients):
    """Adds up the points of all ingredients that are NOT optional."""
    return sum(int(item["points"]) for item in ingredients if not item.get("isOptional"))


# ---------------- 2. WEIGHTED SCORING ----------------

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


# ---------------- 3. MERGE SORT ----------------

def comes_first(a, b):
    """True if recipe a should be shown before recipe b:
    higher score first; if equal, fewer missing items first; then A to Z by name."""
    if a["score"] != b["score"]:
        return a["score"] > b["score"]
    if len(a["missing"]) != len(b["missing"]):
        return len(a["missing"]) < len(b["missing"])
    return a["recipe"]["name"] <= b["recipe"]["name"]


def merge_sort(items):
    """Divide and conquer: split the list in half, sort each half, then merge."""
    if len(items) <= 1:
        return items                       # 0 or 1 item is already sorted
    middle = len(items) // 2
    left = merge_sort(items[:middle])      # sort the left half
    right = merge_sort(items[middle:])     # sort the right half
    return merge(left, right)


def merge(left, right):
    """Joins two sorted lists into one sorted list."""
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if comes_first(left[i], right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])                # whatever is left over is already sorted
    result.extend(right[j:])
    return result


def group_results(recipes, have_ids):
    """Scores every recipe, drops 0%, sorts best first and splits into 3 groups."""
    scored = []
    for recipe in recipes:
        result = score_recipe(recipe, have_ids)
        if result["score"] > 0:
            result["recipe"] = recipe
            scored.append(result)

    scored = merge_sort(scored)   # MERGE SORT: highest score first

    groups = {"abhi": [], "thora": [], "chahiye": []}
    for r in scored:
        groups[group_for(r["score"])].append(r)
    return scored, groups


# ---------------- 4. GREEDY ----------------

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

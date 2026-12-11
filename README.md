# Pantry to Plate

Type what's in your kitchen (or upload a fridge photo). The app shows which recipes you can cook right now, and which **one item to buy** to unlock the most new recipes.

**BS CS 5th Semester Project:** AI + Database + Algorithm

| Part | What it does | File |
| --- | --- | --- |
| **AI** | Reads a fridge photo or messy text ("2 anday, thore chawal") and makes a clean list | `ai.py` |
| **Database** | MongoDB with 3 collections: users, ingredients, recipes | `database.py`, `setup_db.py` |
| **Algorithm** | Our own: scores every recipe with 3/2/1 points, sorts into 3 groups, finds the best item to buy (greedy) | `algorithm.py` |

> **Viva tip:** the AI only *reads* what the user has. *Which recipes to show and in what order* is decided by our own algorithm, not by AI.

---

## How to run it

You need **Python 3.10+** and **MongoDB** (install MongoDB Community Server, or use a free MongoDB Atlas cluster).

```bash
pip install -r requirements.txt
copy .env.example .env        # Mac/Linux: cp .env.example .env   (then edit .env)
python setup_db.py            # creates indexes, admin user, 64 ingredients, 85 recipes
uvicorn main:app --reload
```

Open **http://localhost:8000**

| Login | Email | Password |
| --- | --- | --- |
| Admin | admin@pantrytoplate.test | admin12345 |
| Normal user | ali@example.com | ali12345 |

The admin pages are at **http://localhost:8000/admin**

**Gemini key (optional):** get a free key at https://aistudio.google.com/apikey and put it in `.env` as `GEMINI_API_KEY`. Without it, typing ingredients still works, but photo upload does not.

---

## Files

```
main.py           all user pages: home, confirm, results, recipe, favourites, login, sign up
admin.py          admin pages: recipe list, add/edit recipe, ingredients & synonyms
algorithm.py      OUR ALGORITHM (scoring, groups, greedy shopping tip)
ai.py             AI: Gemini reads the photo / text
database.py       MongoDB connection + password hashing
web.py            small helpers to show pages
setup_db.py       fills the database (safe to run again)
data.py           64 Pakistani ingredients and 85 recipes
templates/        the HTML pages (Jinja2)
static/           style.css and the logo
tests/            tests for the algorithm (python -m pytest)
```

---

## How the app works (user flow)

1. **Home:** the user types ingredients or uploads a photo.
2. **AI** (`ai.py`) turns it into words: `["anda", "chawal", "pyaaz"]`.
3. **Database:** each word is matched to a real ingredient using its name or **synonyms** (`anda` → Egg).
4. **Confirm page:** the user unticks anything wrong.
5. **Algorithm** (`algorithm.py`) scores every recipe and makes 3 groups plus the shopping tip.
6. **Recipe page:** ✓ for ingredients the user has, ✗ for missing ones, then the steps.
7. Logged-in users can **save favourites**. Guests can search, but saving asks them to log in.

## The algorithm

Every ingredient in a recipe has points:

- **3** = main item (egg, rice, chicken)
- **2** = helper (onion, tomato)
- **1** = small item (salt, oil, masala)

Optional items aren't counted.

```
Score = (points of ingredients the user has ÷ total points of the recipe) × 100
```

| Score | Group |
| --- | --- |
| 100% | Abhi Banayein |
| 60–99% | Bas Thora Sa Baqi |
| below 60% | Kuch Cheezein Chahiye |

**Greedy shopping tip:** for every recipe missing exactly **one** item, count that item. The item with the highest count completes the most recipes, so we suggest buying it. It's called *greedy* because it picks the best choice right now without trying every combination.

Example (from the proposal): Ali has egg, rice, onion, oil and salt.
- Egg Fried Rice = 10/10 = **100%**
- Omelette = 6/8 = **75%**
- Chicken Biryani = 5/11 = **45%**
- Tip: *"Tomato khareedein aur 4 nayi recipes unlock karein!"*

## Database (MongoDB)

| Collection | Fields |
| --- | --- |
| `users` | name, email (unique), passwordHash, role (user/admin), **favourites** (list of recipe ids) |
| `ingredients` | name (unique), displayName, urduName, category, **synonyms** (list of other names) |
| `recipes` | name, slug (unique), description, imageUrl, timeMinutes, mealType, steps, **ingredients** (list of {ingredientId, name, points, isOptional}), totalPoints, isPublished |

**Why only 3 collections?** In MongoDB, small lists that belong to one thing are stored *inside* it:
- favourites live inside the user
- synonyms live inside the ingredient
- the ingredient list with points lives inside the recipe

## Hosting (Railway)

`railway.json` runs `python setup_db.py`, then starts the app. Set these variables on Railway: `MONGODB_URI`, `DB_NAME`, `SECRET_KEY`, `GEMINI_API_KEY`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`.

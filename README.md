# Pantry to Plate

Tell the app what's in your kitchen (fridge photo or typed text). It shows the recipes you can cook right now, sorted by our own scoring algorithm, and tells you the **one thing to buy** that unlocks the most new recipes.

**BS CS 5th Semester Project** · AI + Database + Algorithm

| Part | What we used | Where in the code |
| --- | --- | --- |
| **AI** | Google Gemini API: reads fridge photos and messy text, answers cooking questions | `app/ai.py` |
| **Database** | MongoDB, 5 collections, with validation rules and indexes | `app/db.py`, `setup_db.py`, `seed.py` |
| **Algorithm** | Our own: 3/2/1 points scoring, sorting into 3 groups, greedy shopping tip | `app/algorithm.py` |
| Backend | Python **FastAPI** | `main.py`, `app/routers/` |
| Frontend | HTML, CSS, JavaScript (no framework) | `public/` |

> Important for the viva: the AI only *understands the input* and *answers questions*. Which recipes to show, and in which order, is decided by **our own algorithm** in `app/algorithm.py`.

---

## 1. Run it on your laptop

### What you need
- Python 3.10 or newer
- MongoDB: either install [MongoDB Community Server](https://www.mongodb.com/try/download/community) on your laptop, or make a free cluster on [MongoDB Atlas](https://www.mongodb.com/atlas)
- (Optional) a free Gemini API key from <https://aistudio.google.com/apikey>

### Steps

```bash
# 1. Go into the project folder and make a virtual environment
cd pantry-to-plate
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac / Linux

# 2. Install the packages
pip install -r requirements.txt

# 3. Make your settings file
copy .env.example .env         # Windows   (Mac/Linux: cp .env.example .env)
#    then open .env and set MONGODB_URI (and GEMINI_API_KEY if you have one)

# 4. Create the collections + indexes, then add sample data
python setup_db.py
python seed.py

# 5. Start the website
uvicorn main:app --reload
```

Open **http://localhost:8000** in your browser.
FastAPI also makes automatic API docs at **http://localhost:8000/docs** (nice to show in the viva).

### Ready-made logins (created by `seed.py`)
| Who | Email | Password |
| --- | --- | --- |
| Admin | admin@pantrytoplate.test | admin12345 |
| Demo user | ali@example.com | ali12345 |

The admin panel is at **http://localhost:8000/admin/**.

### Quick demo without MongoDB
If MongoDB isn't installed yet, `python demo_server.py` runs the whole app on a fake in-memory database (mongomock) with the same sample data. Everything resets when you stop it. Use the real MongoDB for the final project.

### Without a Gemini key
The app still works: typed ingredients are split and matched without AI, and the Kitchen Wizard answers a few common swaps (soy sauce, tomato, yogurt, onion, oil). Photo upload needs the key.

---

## 2. Try the demo story (Ali, 9 pm in the hostel)

1. Click **Type ingredients** and type: `2 anday, thore chawal, aadha pyaaz, tel aur namak`
2. On **Confirm**, see anda → egg, chawal → rice (the synonyms come from the database).
3. **Results**: Egg Fried Rice and Anda Fry are 100%, Omelette is 75%, Chicken Biryani is 45%. The gold box says **"Tomato khareedein aur 4 nayi recipes unlock karein!"**
4. Open **Egg Fried Rice**, ask the wizard *"Soy sauce nahi hai, kya use karoon?"*
5. Press **Maine yeh banaya**: the login popup appears (guests can't save). Sign up, rate it 5 stars.
6. Open **My Kitchen** to see the history and "Because you loved…" suggestions.
7. Type a word the app doesn't know (e.g. `saunf`), then log in as admin: it shows up under **Words we didn't know**. Add it as an ingredient.

---

## 3. Folder structure

```
pantry-to-plate/
├── main.py              FastAPI app: routes, error handling, serves the website
├── setup_db.py          creates the 5 collections, validation rules, indexes
├── seed.py              fresh start: 2 users + everything in app/data.py
├── load_data.py         adds new items from app/data.py to a live database (no deletes)
├── demo_server.py       runs the app with a fake in-memory MongoDB (no install)
├── requirements.txt
├── .env.example         copy to .env and fill in
├── app/
│   ├── data.py          64 Pakistani ingredients (+ Urdu names) and 85 recipes
│   ├── algorithm.py     OUR ALGORITHM: clean words, score, group, greedy tip
│   ├── ai.py            Gemini: read photo/text, Kitchen Wizard answers
│   ├── auth.py          bcrypt passwords, JWT login tokens, admin check
│   ├── db.py            MongoDB connection
│   ├── errors.py        one simple error type
│   └── routers/
│       ├── auth.py      sign up, log in
│       ├── pantry.py    read photo/text, match words to ingredients
│       ├── recipes.py   search + score, recipe page, ask the wizard
│       ├── me.py        favourites, "Maine yeh banaya", My Kitchen
│       └── admin.py     dashboard, ingredients, synonyms, recipes, unknown words
├── public/              the website
│   ├── index.html, add.html, confirm.html, results.html, recipe.html, kitchen.html
│   ├── admin/           index.html, recipe.html, ingredients.html
│   ├── css/style.css    the "soft & magical" design
│   ├── js/              one small script per page + app.js (shared)
│   └── img/             wizard logo
└── tests/               pytest tests (algorithm + every API route)
```

---

## 4. How the algorithm works

Every ingredient in a recipe has points: **3** = main (egg, rice, chicken), **2** = helper (onion, tomato), **1** = small (salt, oil, masala). Optional items (like soy sauce) are not counted.

```
Score = (points of ingredients the user has ÷ total points of the recipe) × 100
```

- **100%** → *Abhi Banayein*
- **60–99%** → *Bas Thora Sa Baqi* (the 60 can be changed: `ALMOST_THERE` in `app/algorithm.py`)
- **below 60%** → *Kuch Cheezein Chahiye*

**Greedy shopping tip:** for every recipe missing exactly one item, count that item. The item with the highest count completes the most recipes, so we suggest it. It's called greedy because it picks the best-looking choice right now, without trying every combination.

---

## 5. Database (MongoDB)

Database `pantry_to_plate`, 5 collections (the full design is in the separate MongoDB design document):

| Collection | Stores |
| --- | --- |
| `users` | name, email (unique), bcrypt password hash, role (user/admin), favourites (array of recipe ids) |
| `ingredients` | standard name (unique), display name, Urdu name, category, **synonyms** array |
| `recipes` | name, slug, time, steps, **ingredients array with points**, totalPoints, ratings, published |
| `cookingHistory` | userId, recipeId, recipe name, rating, date |
| `unknownWords` | words users typed that matched nothing, how many times, status |

---

## 6. API list

| Method | Path | Who |
| --- | --- | --- |
| POST | `/api/auth/signup`, `/api/auth/login` | everyone |
| GET | `/api/auth/me` | logged in |
| GET | `/api/pantry/status` | everyone |
| POST | `/api/pantry/read` (photo and/or text) | everyone |
| POST | `/api/pantry/match` | everyone |
| POST | `/api/recipes/search` | everyone |
| GET | `/api/recipes/{slug}` | everyone |
| POST | `/api/recipes/{slug}/ask` | everyone |
| GET | `/api/me/kitchen` | logged in |
| POST / DELETE | `/api/me/favourites` | logged in |
| POST | `/api/me/cooked` | logged in |
| GET | `/api/admin/stats` | admin |
| GET / POST / PUT / DELETE | `/api/admin/ingredients…` (+ `/synonyms`) | admin |
| GET / POST / PUT / PATCH / DELETE | `/api/admin/recipes…` | admin |
| GET / PATCH | `/api/admin/unknown-words` | admin |

---

## 7. Tests

```bash
pytest
```
22 tests: the algorithm (scores from the proposal, groups, greedy tip) and every API route (sign up, matching, search, favourites, cooking history, admin). They use mongomock, so no MongoDB server is needed. Note: mongomock does not check MongoDB's `$jsonSchema` rules; a real MongoDB does.

## 8. Hosting on Railway

The app runs on [Railway](https://railway.com) with two services in one project:
- **MongoDB** (Railway's Mongo database)
- **pantry-to-plate** (this repo; deploys automatically on every push to `main`)

`railway.json` tells Railway how to start the app: it runs `setup_db.py`, then `seed.py --if-empty` (fills an empty database), then `load_data.py` (adds any new ingredients/recipes from `app/data.py` without deleting anything), then starts uvicorn.

**Adding recipes in bulk:** add them to `app/data.py` and push. On the next deploy, `load_data.py` inserts only the new ones. Recipes edited in the admin panel are never overwritten.

Variables on the app service:

| Variable | Value |
| --- | --- |
| `MONGODB_URI` | `${{MongoDB.MONGO_URL}}` (Railway fills it in) |
| `DB_NAME` | `pantry_to_plate` |
| `JWT_SECRET` | a long random secret |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | the admin login made on first start |
| `GEMINI_API_KEY` | your Gemini key (optional; turns on photo reading and the wizard) |

## 9. Things to fill in
- `[UNIVERSITY NAME]` in the footer: `public/js/app.js`, function `renderFooter`
- Recipe photos: add an image link in the admin recipe form (otherwise a soft bowl icon is shown)

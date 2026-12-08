# demo_server.py
# Runs the app WITHOUT installing MongoDB, using mongomock (a fake MongoDB in memory).
# Good for a quick try or a demo on a laptop with no MongoDB.
# Data is lost when you stop it. For the real project use MongoDB + main.py.
#
# Run:  python demo_server.py     then open http://localhost:8000

import mongomock
import uvicorn

import seed
from app import db as db_module
from main import app

fake_db = mongomock.MongoClient()["pantry_to_plate"]
db_module.set_db(fake_db)
seed.seed(fake_db)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)

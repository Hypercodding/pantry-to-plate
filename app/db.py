# db.py
# Connects to MongoDB once and shares the database with the whole app.

import os
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
DB_NAME = os.getenv("DB_NAME", "pantry_to_plate")

_client = None
_db = None


def get_db():
    """Returns the database. Connects the first time it is called."""
    global _client, _db
    if _db is None:
        _client = MongoClient(MONGODB_URI)
        _db = _client[DB_NAME]
    return _db


def set_db(database):
    """Used by the tests to plug in a fake (in-memory) database."""
    global _db
    _db = database


def to_object_id(value):
    """Turns a string id into an ObjectId. Returns None if it is not a valid id."""
    if isinstance(value, ObjectId):
        return value
    if value and ObjectId.is_valid(str(value)):
        return ObjectId(str(value))
    return None

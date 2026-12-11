# database.py
# Connects to MongoDB and gives every file the same "db" object.
# Collections we use: users, ingredients, recipes

import os

import bcrypt
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017"))
db = client[os.getenv("DB_NAME", "pantry_to_plate")]


def to_id(text):
    """Turns a string like '6750b2...' into an ObjectId. Returns None if it is not valid."""
    if ObjectId.is_valid(str(text)):
        return ObjectId(str(text))
    return None


def hash_password(password):
    """We never save the real password, only this scrambled version."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def check_password(password, password_hash):
    return bcrypt.checkpw(password.encode(), password_hash.encode())

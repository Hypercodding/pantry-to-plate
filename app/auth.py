# auth.py
# Passwords (bcrypt), login tokens (JWT) and the checks used by routes:
#   current_user  -> the logged-in user, or None for a guest
#   require_login -> stops guests
#   require_admin -> stops everyone who is not an admin

import os
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import Depends, Header

from .db import get_db, to_object_id
from .errors import ApiError

load_dotenv()
SECRET = os.getenv("JWT_SECRET", "dev-only-secret-please-change-me-in-env-file")


def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=10)).decode()


def check_password(password, password_hash):
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def make_token(user):
    """Makes a token that the browser keeps and sends back with every request."""
    data = {"id": str(user["_id"]), "role": user["role"], "exp": datetime.now(timezone.utc) + timedelta(days=7)}
    return jwt.encode(data, SECRET, algorithm="HS256")


def public_user(user):
    """What we send to the browser about a user (never the password hash)."""
    return {"id": str(user["_id"]), "name": user["name"], "email": user["email"], "role": user["role"]}


def current_user(authorization: str = Header(default="")):
    """Reads 'Authorization: Bearer <token>'. Returns the user, or None for guests."""
    if not authorization.startswith("Bearer "):
        return None
    try:
        data = jwt.decode(authorization[7:], SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None  # bad or expired token: treat as guest
    return get_db().users.find_one({"_id": to_object_id(data.get("id"))})


def require_login(user=Depends(current_user)):
    if not user:
        raise ApiError(401, "Please log in first.")
    return user


def require_admin(user=Depends(current_user)):
    if not user:
        raise ApiError(401, "Please log in first.")
    if user["role"] != "admin":
        raise ApiError(403, "Admins only.")
    return user

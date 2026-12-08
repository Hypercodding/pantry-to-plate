# routers/auth.py
#   POST /api/auth/signup   POST /api/auth/login   GET /api/auth/me

import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..auth import check_password, hash_password, make_token, public_user, require_login
from ..db import get_db
from ..errors import ApiError

router = APIRouter(prefix="/api/auth", tags=["auth"])


class SignupBody(BaseModel):
    name: str = ""
    email: str = ""
    password: str = ""


class LoginBody(BaseModel):
    email: str = ""
    password: str = ""


@router.post("/signup", status_code=201)
def signup(body: SignupBody):
    name = body.name.strip()
    email = body.email.strip().lower()

    if len(name) < 2:
        raise ApiError(400, "Please enter your name.")
    if not re.match(r"^\S+@\S+\.\S+$", email):
        raise ApiError(400, "Please enter a valid email.")
    if len(body.password) < 8:
        raise ApiError(400, "Password must be at least 8 characters.")

    users = get_db().users
    if users.find_one({"email": email}):
        raise ApiError(409, "This email is already registered. Please log in.")

    now = datetime.now(timezone.utc)
    user = {
        "name": name, "email": email,
        "passwordHash": hash_password(body.password),
        "role": "user", "favourites": [],
        "createdAt": now, "updatedAt": now, "lastLoginAt": now,
    }
    user["_id"] = users.insert_one(user).inserted_id
    return {"token": make_token(user), "user": public_user(user)}


@router.post("/login")
def login(body: LoginBody):
    email = body.email.strip().lower()
    users = get_db().users
    user = users.find_one({"email": email})
    if not user or not check_password(body.password, user["passwordHash"]):
        raise ApiError(401, "Wrong email or password.")

    users.update_one({"_id": user["_id"]}, {"$set": {"lastLoginAt": datetime.now(timezone.utc)}})
    return {"token": make_token(user), "user": public_user(user)}


@router.get("/me")
def me(user=Depends(require_login)):
    return {"user": public_user(user)}

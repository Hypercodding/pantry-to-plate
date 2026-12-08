# main.py
# Starts the Pantry to Plate website and API (FastAPI).
# Run:  uvicorn main:app --reload    then open http://localhost:8000
# API docs (made automatically by FastAPI): http://localhost:8000/docs

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pymongo.errors import DuplicateKeyError, PyMongoError, WriteError

from app.ai import ai_enabled
from app.errors import ApiError
from app.routers import admin, auth, me, pantry, recipes

app = FastAPI(title="Pantry to Plate API", description="AI + MongoDB + our own scoring algorithm")


# ---------- Errors: always answer {"error": "...", "message": "..."} ----------
@app.exception_handler(ApiError)
def handle_api_error(request: Request, err: ApiError):
    return JSONResponse(status_code=err.status, content={"error": err.error, "message": err.message})


@app.exception_handler(RequestValidationError)
def handle_bad_input(request: Request, err: RequestValidationError):
    return JSONResponse(status_code=400, content={"error": "Some of the information sent is missing or wrong."})


@app.exception_handler(DuplicateKeyError)
def handle_duplicate(request: Request, err: DuplicateKeyError):
    return JSONResponse(status_code=409, content={"error": "This already exists."})


@app.exception_handler(WriteError)
def handle_write_error(request: Request, err: WriteError):
    if err.code == 121:  # MongoDB validator said no
        return JSONResponse(status_code=400, content={"error": "The data broke a database rule (validation failed)."})
    return JSONResponse(status_code=500, content={"error": "Database error. Please try again."})


@app.exception_handler(PyMongoError)
def handle_db_down(request: Request, err: PyMongoError):
    print("MongoDB error:", err)
    return JSONResponse(status_code=503, content={"error": "Can't reach the database. Is MongoDB running?"})


# ---------- API routes ----------
app.include_router(auth.router)
app.include_router(pantry.router)
app.include_router(recipes.router)
app.include_router(me.router)
app.include_router(admin.router)


@app.get("/api/health")
def health():
    return {"ok": True, "aiEnabled": ai_enabled()}


# ---------- Website pages (HTML, CSS, JS, images) ----------
# Mounted last so it doesn't hide the API routes above.
PUBLIC = Path(__file__).parent / "public"
app.mount("/", StaticFiles(directory=PUBLIC, html=True), name="site")

print("AI: Gemini is ON" if ai_enabled() else "AI: OFF (no GEMINI_API_KEY) - typed text still works")

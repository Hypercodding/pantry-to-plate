# web.py
# Small helpers used by main.py and admin.py to show pages.

from fastapi.templating import Jinja2Templates

from database import db, to_id

templates = Jinja2Templates(directory="templates")


def get_user(request):
    """Returns the logged-in user from MongoDB, or None for a guest."""
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return db.users.find_one({"_id": to_id(user_id)})


def page(request, template, data=None):
    """Shows an HTML page. Every page also gets the logged-in user (for the menu)."""
    data = data or {}
    data["user"] = get_user(request)
    return templates.TemplateResponse(request, template, data)


def safe_link(link):
    """Only allow links inside our own site (stops people sending users to other sites)."""
    return link if link.startswith("/") and not link.startswith("//") else "/"

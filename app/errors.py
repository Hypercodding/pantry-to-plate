# errors.py
# One simple error type. The website always gets {"error": "...", "message": "..."}.


class ApiError(Exception):
    def __init__(self, status, error, message=None):
        self.status = status
        self.error = error            # short text or code, e.g. "ai_resting"
        self.message = message or error  # friendly text shown to the user

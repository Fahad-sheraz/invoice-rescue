"""How the API knows who is logged in. settings.py uses this for every API."""
from rest_framework.authentication import SessionAuthentication


class SessionLogin(SessionAuthentication):
    """Django's normal session login, with its CSRF check.

    One small change: a visitor who is not logged in gets error 401 instead of 403.
    So React can tell "please log in" apart from "this is not allowed".
    """

    def authenticate_header(self, request):
        return "Session"

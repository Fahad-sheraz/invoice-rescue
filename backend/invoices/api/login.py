"""Login and logout. There is one kind of user: the admin."""
from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework.decorators import api_view
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .request_data import read_text


# REST framework only checks CSRF for people who are already logged in.
# The login form needs the check too, so we add it here ourselves.
@method_decorator([ensure_csrf_cookie, csrf_protect], name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        """Tell React who is logged in. This also gives the browser its CSRF cookie."""
        return Response({"username": request.user.username or None})

    def post(self, request):
        user = authenticate(
            request,
            username=read_text(request.data, "username"),
            password=read_text(request.data, "password"),
        )
        if user is None:
            # We do not say which one is wrong, because that would help a stranger.
            return Response({"error": "Wrong username or password."}, status=400)
        login(request, user)
        return Response({"username": user.username})


@api_view(["POST"])
def logout_view(request):
    logout(request)
    return Response({"username": None})

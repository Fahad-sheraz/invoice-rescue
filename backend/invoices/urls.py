from django.urls import path

from . import login, views

urlpatterns = [
    path("login/", login.LoginView.as_view()),
    path("logout/", login.logout_view),
    path("imports/preview/", views.preview_import),
]

"""Things that every test can use."""
import os
import secrets
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth.models import User
from rest_framework.test import APIClient

SAMPLE_FILE = Path(settings.PROJECT_DIR) / "sample" / "client-invoices.csv"

# The browser tests run a small event loop. Django would then refuse to use the database,
# because it cannot know that our tests do only one thing at a time.
os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"


def pytest_addoption(parser):
    parser.addoption(
        "--save-screenshots", action="store_true", help="Save new pictures in the screenshots folder."
    )


def pytest_sessionstart(session):
    # Tests fill and empty the database, so they must never touch the live one.
    if not settings.DATABASE_IS_LOCAL:
        pytest.exit("Stopped. Tests only run on a local database, never on the live one.", 1)


@pytest.fixture(autouse=True)
def fast_passwords(settings):
    """The normal password hash is slow on purpose. In tests that only costs time."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def sample():
    """The bytes of the client's file."""
    return SAMPLE_FILE.read_bytes()


@pytest.fixture
def password():
    """A new random password for every test, so there is no password in the code."""
    return secrets.token_urlsafe(20)


@pytest.fixture
def admin(db, password):
    return User.objects.create_superuser("test-admin", password=password)


@pytest.fixture
def api(admin):
    """A browser stand-in that is already logged in."""
    client = APIClient()
    client.force_login(admin)
    return client

"""Every API needs a login."""
from io import StringIO

import pytest
from django.core.management import call_command
from django.db import connection
from django.urls import get_resolver
from rest_framework.test import APIClient

from .helpers import import_file


def all_api_addresses():
    """Read the addresses from urls.py, so a new API can never be forgotten in this test."""
    api_urls = next(entry for entry in get_resolver().url_patterns if str(entry.pattern) == "api/")
    for entry in api_urls.url_patterns:
        address = str(entry.pattern).replace("<int:import_id>", "1")
        yield "/api/" + address.replace("<int:conflict_id>", "1").replace("<int:invoice_id>", "1")


def test_we_found_all_addresses():
    assert len(list(all_api_addresses())) == 15


@pytest.mark.parametrize("address", [a for a in all_api_addresses() if a != "/api/login/"])
@pytest.mark.parametrize("method", ["get", "post"])
def test_a_visitor_without_login_is_refused(db, address, method):
    assert getattr(APIClient(), method)(address).status_code == 401


def test_a_post_without_the_csrf_token_is_refused(admin):
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(admin)
    assert client.post("/api/imports/preview/").status_code == 403
    assert client.post("/api/logout/").status_code == 403


def test_unknown_api_address_is_not_the_react_page(api):
    assert api.get("/api/nothing/").status_code == 404


def test_the_database_shows_nothing_to_other_users(api, sample):
    """What protect_tables is for: another database user, like the Data API of Supabase, sees no rows."""
    call_command("protect_tables", stdout=StringIO())
    import_file(api, sample)
    tables = connection.introspection.table_names()
    assert "invoices_invoice" in tables and "auth_user" in tables

    with connection.cursor() as cursor:
        # The test runs in a transaction, so this user disappears again after the test.
        cursor.execute("CREATE ROLE stranger")
        cursor.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO stranger")
        cursor.execute("SET LOCAL ROLE stranger")
        for table in tables:
            cursor.execute(f'SELECT count(*) FROM "{table}"')
            assert cursor.fetchone()[0] == 0, table
        cursor.execute("RESET ROLE")

    assert len(api.get("/api/invoices/").json()["rows"]) == 13  # Django still sees everything

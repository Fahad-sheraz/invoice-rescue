"""The History page."""
from datetime import datetime, timezone

from invoices.services.formatting import format_time
from invoices.models import ImportRun

from .helpers import counts, import_file


def test_imports_are_listed_with_the_newest_first(api, sample):
    import_file(api, sample)
    import_file(api, sample)
    rows = api.get("/api/imports/").json()["rows"]
    assert [counts(row) for row in rows] == [[0, 14, 1, 5], [13, 1, 1, 5]]
    assert rows[0]["file_name"] == "client-invoices.csv"
    assert api.get(f"/api/imports/{rows[0]['id']}/").json() == rows[0]


def test_times_are_shown_in_pakistan_time():
    assert format_time(datetime(2026, 12, 25, 10, 45, tzinfo=timezone.utc)) == "25/12/2026 3:45 PM"
    assert format_time(datetime(2026, 12, 25, 19, 5, tzinfo=timezone.utc)) == "26/12/2026 12:05 AM"
    assert format_time(datetime(2026, 12, 25, 7, 0, tzinfo=timezone.utc)) == "25/12/2026 12:00 PM"


def test_history_cannot_be_edited_or_deleted(api, sample):
    saved = import_file(api, sample)
    for address in ("/api/imports/", f"/api/imports/{saved['id']}/", "/api/changes/"):
        for method in (api.put, api.patch, api.delete):
            assert method(address).status_code == 405
    assert ImportRun.objects.count() == 1

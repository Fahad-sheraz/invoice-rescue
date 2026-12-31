"""The delivery proof: one test for each point of the final task, all with the client's real file.

Run only these tests, with their names:
    pytest invoices/tests/test_delivery_proof.py -v
"""
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction

from invoices.models import Change, Conflict, Customer, Invoice

from .helpers import counts, import_file, read_download


def money(api):
    """The four totals of the dashboard."""
    dashboard = api.get("/api/dashboard/").json()
    return {name: dashboard[name]["amount"] for name in ("paid", "refunded", "net", "pending")}


def reviews(api):
    return [row["invoice_no"] for row in api.get("/api/needs-review/").json()["rows"]]


def fix(api, invoice_no, **data):
    invoice = Invoice.objects.get(invoice_no=invoice_no)
    return api.post(f"/api/invoices/{invoice.id}/fix/", data, format="json")


@pytest.fixture
def preview(api, sample):
    file = SimpleUploadedFile("client-invoices.csv", sample)
    return api.post("/api/imports/preview/", {"file": file}).json()


def test_1_preview_shows_13_valid_1_duplicate_1_conflict_5_rejected(preview):
    assert preview["total_rows"] == 20
    assert preview["counts"] == {"valid": 13, "duplicate": 1, "conflict": 1, "rejected": 5}
    assert Invoice.objects.count() == 0  # a preview saves nothing


def test_2_every_rejected_row_has_its_reason(preview):
    assert [(row["row_number"], row["message"]) for row in preview["rejected"]] == [
        (6, "Invalid email"),
        (9, "Date does not exist (31/02/2026)"),
        (13, "Phone number too short"),
        (14, "Amount contains the letter O"),
        (19, "Missing invoice number"),
    ]


def test_3_dashboard_totals(api, sample):
    import_file(api, sample)
    assert money(api) == {
        "paid": "20650.50",
        "refunded": "1600.00",
        "net": "19050.50",
        "pending": "750.25",
    }


def test_4_importing_the_same_file_again_creates_0_new_invoices(api, sample):
    assert counts(import_file(api, sample)) == [13, 1, 1, 5]
    saved = list(Invoice.objects.order_by("id").values())
    totals = money(api)

    assert counts(import_file(api, sample)) == [0, 14, 1, 5]

    assert list(Invoice.objects.order_by("id").values()) == saved  # nothing new and nothing changed
    assert money(api) == totals
    assert Customer.objects.count() == 12
    assert Conflict.objects.count() == 1  # the same conflict, not a second one


def test_4b_the_database_itself_refuses_a_second_invoice_with_the_same_number(api, sample):
    """Even if our Python code had a mistake, PostgreSQL would not save the duplicate."""
    import_file(api, sample)
    copy = Invoice.objects.get(invoice_no="INV-1001")
    copy.pk = None  # Django would now save it as a new invoice
    with pytest.raises(IntegrityError, match="invoice_no"), transaction.atomic():
        copy.save(force_insert=True)
    assert Invoice.objects.count() == 13


def test_5_resolving_the_conflict_updates_the_totals_and_the_history(api, sample, admin):
    import_file(api, sample)
    conflict = Conflict.objects.get()
    assert money(api)["net"] == "19050.50"  # the old amount stays until the admin decides
    assert Change.objects.count() == 0

    api.post(f"/api/conflicts/{conflict.id}/decision/", {"decision": "use_new"})

    assert money(api) == {
        "paid": "21150.50",
        "refunded": "1600.00",
        "net": "19550.50",
        "pending": "750.25",
    }
    [change] = api.get("/api/changes/").json()["rows"]
    assert (change["invoice_no"], change["field"]) == ("INV-1002", "Amount")
    assert (change["old_value"], change["new_value"]) == ("Rs 2,000.00", "Rs 2,500.00")
    assert (change["changed_by"], change["note"]) == (admin.username, "Conflict: used new")


def test_6_needs_review_has_the_missing_phone_and_the_zero_amount(api, sample):
    import_file(api, sample)
    rows = api.get("/api/needs-review/").json()["rows"]
    assert [(row["invoice_no"], row["phone_is_missing"], row["amount_is_zero"]) for row in rows] == [
        ("INV-1005", True, False),
        ("INV-1013", False, True),
    ]

    fix(api, "INV-1005", phone="0307-1231234")
    assert reviews(api) == ["INV-1013"]
    fix(api, "INV-1013", amount="Rs 1,000")
    assert reviews(api) == []
    assert Change.objects.count() == 2  # both fixes are in the history


def test_7_clean_export_has_13_rows_and_the_same_totals_as_the_dashboard(api, sample):
    import_file(api, sample)
    header, *lines = read_download(api.get("/api/invoices/export/"))
    rows = [dict(zip(header, line)) for line in lines]
    assert len(rows) == 13

    def total(status):
        return sum(Decimal(row["amount"]) for row in rows if row["status"] == status)

    dashboard = money(api)
    assert total("paid") == Decimal("20650.50") == Decimal(dashboard["paid"])
    assert total("refunded") == Decimal("1600.00") == Decimal(dashboard["refunded"])
    assert total("paid") - total("refunded") == Decimal("19050.50") == Decimal(dashboard["net"])
    assert total("pending") == Decimal("750.25") == Decimal(dashboard["pending"])
    assert total("cancelled") == Decimal("2600.00")  # in the file, but not in the money totals
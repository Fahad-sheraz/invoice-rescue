"""The real import: what is saved, and what happens if the same file comes again."""
import time

import pytest
from django.apps import apps
from django.core.files.uploadedfile import SimpleUploadedFile

from invoices.services import importer
from invoices.models import Change, Conflict, Customer, ImportRow, ImportRun, Invoice

from .helpers import COLUMNS, counts, import_file, make_csv


def everything_saved():
    """How many rows every table of our app has."""
    return {model.__name__: model.objects.count() for model in apps.get_app_config("invoices").get_models()}


def test_first_import_of_the_client_file(api, sample):
    saved = import_file(api, sample)

    assert counts(saved) == [13, 1, 1, 5]
    assert saved["total_rows"] == 20
    assert Invoice.objects.count() == 13
    assert Customer.objects.count() == 12
    assert Conflict.objects.count() == 1
    assert api.get("/api/open-work/").json() == {"conflicts": 1, "needs_review": 2}

    sara = Invoice.objects.get(invoice_no="INV-1002")
    assert str(sara.amount) == "2000.00"  # the conflict did not overwrite the saved amount
    ali, ahmed = Invoice.objects.filter(phone="+923001234567").order_by("invoice_no")
    assert ali.customer == ahmed.customer
    assert (ali.customer_name, ahmed.customer_name) == ("Ali Khan", "Ahmed Ali")


def test_every_row_is_stored_with_its_original_text(api, sample):
    saved = import_file(api, sample)

    rows = ImportRow.objects.filter(import_run=saved["id"]).order_by("row_number")
    assert [row.row_number for row in rows] == list(range(2, 22))
    first = rows[0]
    assert first.cells[2:6] == ["0300-1234567", " Ali@Example.com ", "01/12/2026", "Rs 1,250.50"]
    assert (rows[4].result, rows[4].message) == ("rejected", "Invalid email")
    assert (rows[6].result, rows[6].message) == ("valid", "Phone is missing")


def test_preview_leaves_the_database_unchanged(api, sample):
    import_file(api, sample)
    before = everything_saved()
    answer = api.post("/api/imports/preview/", {"file": SimpleUploadedFile("a.csv", sample)})
    assert answer.status_code == 200
    assert everything_saved() == before


# --- Importing the same file again ------------------------------------------


def test_same_file_again_while_the_conflict_is_open(api, sample):
    import_file(api, sample)
    assert counts(import_file(api, sample)) == [0, 14, 1, 5]
    assert Invoice.objects.count() == 13
    assert Conflict.objects.count() == 1  # the same one, no new conflict
    assert ImportRun.objects.count() == 2


@pytest.mark.parametrize("decision", ["keep_old", "use_new"])
def test_same_file_again_after_the_decision(api, sample, decision):
    import_file(api, sample)
    api.post(f"/api/conflicts/{Conflict.objects.get().id}/decision/", {"decision": decision})
    assert counts(import_file(api, sample)) == [0, 15, 0, 5]


def test_same_file_again_after_both_fixes(api, sample):
    import_file(api, sample)
    phone, zero = Invoice.objects.filter(invoice_no__in=["INV-1005", "INV-1013"]).order_by("invoice_no")
    assert api.post(f"/api/invoices/{phone.id}/fix/", {"phone": "0307-1231234"}).status_code == 200
    assert api.post(f"/api/invoices/{zero.id}/fix/", {"amount": "750"}).status_code == 200
    assert counts(import_file(api, sample)) == [0, 14, 1, 5]


# --- Safety -----------------------------------------------------------------


def test_if_the_counts_changed_nothing_is_saved_and_a_new_preview_comes_back(api, sample):
    import_file(api, sample)
    before = everything_saved()
    old_counts = {"valid": 13, "duplicate": 1, "conflict": 1, "rejected": 5}

    answer = api.post("/api/imports/", {"file": SimpleUploadedFile("a.csv", sample), **old_counts})

    assert answer.status_code == 409
    assert "Nothing was saved" in answer.json()["error"]
    assert answer.json()["preview"]["counts"] == {"valid": 0, "duplicate": 14, "conflict": 1, "rejected": 5}
    assert everything_saved() == before


def test_import_without_a_preview_is_refused(api, sample):
    answer = api.post("/api/imports/", {"file": SimpleUploadedFile("a.csv", sample)})
    assert answer.status_code == 400
    assert ImportRun.objects.count() == 0


def test_if_saving_fails_in_the_middle_nothing_is_saved(api, sample, monkeypatch):
    def broken(*args):
        raise RuntimeError("The power went out")

    # This is the last step, so invoices, rows and customers were already written.
    monkeypatch.setattr(importer, "save_new_conflicts", broken)
    with pytest.raises(RuntimeError):
        import_file(api, sample)
    assert set(everything_saved().values()) == {0}


def test_a_later_file_fills_in_a_blank_phone_of_a_customer(api):
    import_file(api, make_csv({"invoice_no": "A", "phone": ""}))
    import_file(api, make_csv({"invoice_no": "B", "phone": "0300-1234567"}))
    customer = Customer.objects.get()
    assert customer.phone == "+923001234567"
    # The first invoice itself is still without a phone, so it stays in Needs Review.
    assert Invoice.objects.get(invoice_no="A").phone == ""


def test_broken_rows_and_strange_names_are_kept(api):
    data = make_csv({"customer_name": "زینب"}) + b"INV-2,only two\r\n"
    saved = import_file(api, data, name="weird \u062a name.csv")
    assert counts(saved) == [1, 0, 0, 1]
    assert Invoice.objects.get().customer_name == "زینب"
    assert Change.objects.count() == 0


def test_the_biggest_file_is_imported_fast_enough(api):
    line = "BIG-{0},Customer {0},03{0:09d},c{0}@example.com,01/12/2026,100,Cash,paid"
    lines = [",".join(COLUMNS), *(line.format(number) for number in range(10_000))]
    start = time.monotonic()
    saved = import_file(api, "\n".join(lines).encode())
    assert counts(saved) == [10_000, 0, 0, 0]
    assert time.monotonic() - start < 25  # the live server stops a request after some time

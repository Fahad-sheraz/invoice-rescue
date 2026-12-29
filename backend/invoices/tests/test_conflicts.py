"""Keep old, use new, and what the history says about it."""
import pytest

from invoices.models import Change, Conflict, Customer, Invoice

from .helpers import import_file, make_csv


@pytest.fixture
def conflict(api, sample):
    import_file(api, sample)
    return Conflict.objects.get()


def decide(api, conflict, decision):
    return api.post(f"/api/conflicts/{conflict.id}/decision/", {"decision": decision})


def test_open_conflict_shows_both_versions(api, conflict):
    answer = api.get("/api/conflicts/").json()
    assert (answer["open_count"], answer["resolved_count"]) == (1, 0)
    row = answer["rows"][0]
    assert (row["invoice_no"], row["customer_name"]) == ("INV-1002", "Sara Ahmed")
    assert (row["old_source"], row["new_source"]) == ("row 3", "row 5")
    different = [field for field in row["fields"] if field["is_different"]]
    assert different == [
        {"name": "amount", "label": "Amount", "old": "Rs 2,000.00", "new": "Rs 2,500.00", "is_different": True}
    ]


def test_keep_old(api, conflict, admin):
    assert decide(api, conflict, "keep_old").status_code == 200

    assert str(Invoice.objects.get(invoice_no="INV-1002").amount) == "2000.00"
    change = Change.objects.get()
    assert (change.field, change.old_value, change.new_value) == ("Amount", "Rs 2,000.00", "Rs 2,000.00")
    assert change.note == "Conflict: kept old, the new row said Rs 2,500.00"
    assert change.changed_by == admin

    resolved = api.get("/api/conflicts/?tab=resolved").json()
    assert (resolved["open_count"], resolved["resolved_count"]) == (0, 1)
    assert resolved["rows"][0]["decision"] == "Kept old"
    assert resolved["rows"][0]["decided_by"] == admin.username
    assert resolved["rows"][0]["decided_at"]


def test_use_new_changes_the_totals(api, conflict):
    assert decide(api, conflict, "use_new").status_code == 200

    totals = api.get("/api/dashboard/").json()
    assert totals["paid"]["amount"] == "21150.50"
    assert totals["net"]["amount"] == "19550.50"
    card = next(row for row in totals["by_method"] if row["method"] == "Card")
    assert card["amount"] == "5800.00"

    change = Change.objects.get()
    assert (change.old_value, change.new_value) == ("Rs 2,000.00", "Rs 2,500.00")
    assert change.note == "Conflict: used new"
    # The Resolved tab still shows what the two versions were on that day.
    [amount] = [
        field
        for field in api.get("/api/conflicts/?tab=resolved").json()["rows"][0]["fields"]
        if field["is_different"]
    ]
    assert (amount["old"], amount["new"]) == ("Rs 2,000.00", "Rs 2,500.00")


def test_a_conflict_can_be_decided_only_once(api, conflict):
    decide(api, conflict, "keep_old")
    assert decide(api, conflict, "use_new").status_code == 409
    assert str(Invoice.objects.get(invoice_no="INV-1002").amount) == "2000.00"
    assert Change.objects.count() == 1


def test_a_wrong_decision_is_refused(api, conflict):
    assert decide(api, conflict, "delete").status_code == 400
    assert api.post("/api/conflicts/999999/decision/", {"decision": "keep_old"}).status_code == 404


def test_use_new_with_another_phone_moves_the_invoice_to_that_customer(api):
    import_file(
        api,
        make_csv(
            {"invoice_no": "A", "phone": "0300-1111111", "email": ""},
            {"invoice_no": "B", "phone": "0300-2222222", "email": "", "customer_name": "Sara"},
            {"invoice_no": "A", "phone": "0300-2222222", "email": ""},
        ),
    )
    decide(api, Conflict.objects.get(), "use_new")
    assert Invoice.objects.get(invoice_no="A").customer == Invoice.objects.get(invoice_no="B").customer
    assert Customer.objects.count() == 1  # the empty entry is gone


def test_two_different_conflicts_for_one_invoice_are_decided_separately(api):
    import_file(api, make_csv({}, {"amount": "600"}, {"amount": "700"}))
    first, second = Conflict.objects.order_by("id")
    decide(api, first, "use_new")
    second.refresh_from_db()
    assert second.decision == ""
    [row] = api.get("/api/conflicts/").json()["rows"]
    amount = next(field for field in row["fields"] if field["name"] == "amount")
    assert (amount["old"], amount["new"]) == ("Rs 600.00", "Rs 700.00")

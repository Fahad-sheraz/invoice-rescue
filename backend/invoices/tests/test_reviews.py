"""Needs Review: fixing a missing phone and a zero amount."""
import pytest

from invoices.models import Change, Conflict, Customer, Invoice

from .helpers import import_file, make_csv


@pytest.fixture
def imported(api, sample):
    import_file(api, sample)


def fix(api, invoice_no, **data):
    invoice = Invoice.objects.get(invoice_no=invoice_no)
    return api.post(f"/api/invoices/{invoice.id}/fix/", data, format="json")


def list_of_reviews(api):
    return [row["invoice_no"] for row in api.get("/api/needs-review/").json()["rows"]]


def test_the_list(api, imported):
    rows = api.get("/api/needs-review/").json()["rows"]
    assert [(r["invoice_no"], r["phone_is_missing"], r["amount_is_zero"]) for r in rows] == [
        ("INV-1005", True, False),
        ("INV-1013", False, True),
    ]


@pytest.mark.parametrize(
    "phone, message",
    [
        ("0300-123", "Phone number too short"),
        ("abc", "Not a phone number (abc)"),
        ("", "Please type the phone number"),
    ],
)
def test_a_wrong_phone_is_not_saved(api, imported, phone, message):
    answer = fix(api, "INV-1005", phone=phone)
    assert answer.status_code == 400
    assert answer.json()["errors"] == {"phone": message}
    assert Invoice.objects.get(invoice_no="INV-1005").phone == ""
    assert Change.objects.count() == 0


def test_fixing_the_phone(api, imported, admin):
    assert fix(api, "INV-1005", phone="0307-1231234", note="Asked by phone").status_code == 200

    invoice = Invoice.objects.get(invoice_no="INV-1005")
    assert invoice.phone == "+923071231234"
    assert invoice.customer.phone == "+923071231234"
    assert Customer.objects.count() == 12  # the same customer, now with a phone
    assert list_of_reviews(api) == ["INV-1013"]

    [change] = api.get("/api/changes/").json()["rows"]
    del change["id"], change["changed_at"]
    assert change == {
        "invoice_no": "INV-1005",
        "field": "Phone",
        "old_value": "blank",
        "new_value": "+92 307 1231234",
        "changed_by": admin.username,
        "note": "Asked by phone",
    }


def test_a_phone_of_an_existing_customer_links_the_invoice(api, imported):
    fix(api, "INV-1005", phone="0300-1234567")
    assert Invoice.objects.get(invoice_no="INV-1005").customer.name == "Ali Khan"
    assert Customer.objects.count() == 11


@pytest.mark.parametrize(
    "amount, message",
    [
        ("1,00O", "Amount contains the letter O"),
        ("-500", "A negative amount is only allowed for a refund"),
        ("0", 'This is still 0. If that is right, choose "Amount is really 0"'),
        ("", 'Please type the amount, or choose "Amount is really 0"'),
    ],
)
def test_a_wrong_amount_is_not_saved(api, imported, amount, message):
    answer = fix(api, "INV-1013", amount=amount)
    assert answer.status_code == 400
    assert answer.json()["errors"] == {"amount": message}
    assert list_of_reviews(api) == ["INV-1005", "INV-1013"]


def test_fixing_the_amount_updates_the_totals(api, imported):
    assert fix(api, "INV-1013", amount="Rs 1,000").status_code == 200
    assert api.get("/api/dashboard/").json()["paid"]["amount"] == "21650.50"
    assert list_of_reviews(api) == ["INV-1005"]


def test_the_amount_is_really_zero(api, imported):
    assert fix(api, "INV-1013", really_zero=True, note="A gift").status_code == 200
    assert list_of_reviews(api) == ["INV-1005"]
    change = Change.objects.get()
    assert (change.old_value, change.new_value) == ("Rs 0.00", "Rs 0.00")
    assert change.note == "Confirmed: the amount is really 0. A gift"


def test_a_double_click_does_nothing_twice(api, imported):
    fix(api, "INV-1013", really_zero=True)
    assert fix(api, "INV-1013", really_zero=True).status_code == 409
    assert Change.objects.count() == 1


def test_two_problems_can_be_fixed_one_after_the_other(api):
    import_file(api, make_csv({"phone": "", "amount": "0"}))
    assert set(fix(api, "INV-1").json()["errors"]) == {"phone", "amount"}
    assert fix(api, "INV-1", phone="0300-1234567").status_code == 200
    assert list_of_reviews(api) == ["INV-1"]
    assert fix(api, "INV-1", amount="50").status_code == 200
    assert list_of_reviews(api) == []


def test_if_one_of_two_values_is_wrong_nothing_is_saved(api):
    import_file(api, make_csv({"phone": "", "amount": "0"}))
    assert fix(api, "INV-1", phone="0300-1234567", amount="1,50").status_code == 400
    assert Invoice.objects.get().phone == ""


def test_a_fix_can_make_an_open_conflict_unnecessary(api):
    import_file(api, make_csv({"amount": "0"}, {"amount": "500"}))
    fix(api, "INV-1", amount="500")
    conflict = Conflict.objects.get()
    assert conflict.get_decision_display() == "Same after a fix"
    assert api.get("/api/open-work/").json() == {"conflicts": 0, "needs_review": 0}

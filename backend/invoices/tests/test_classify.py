"""Valid, duplicate, conflict or rejected, and which rows belong to one customer."""
import pytest

from invoices.services.importer import check_file

from .helpers import make_csv

pytestmark = pytest.mark.django_db  # check_file also looks at the saved invoices


def check(*rows):
    """Check a small file and return one result for every row."""
    return check_file("test.csv", make_csv(*rows)).results


def kinds(*rows):
    return [result.result for result in check(*rows)]


def test_the_client_file(sample):
    checked = check_file("client-invoices.csv", sample)

    assert checked.counts == {"valid": 13, "duplicate": 1, "conflict": 1, "rejected": 5}
    messages = {r.row.number: (r.result, r.message) for r in checked.results if r.message}
    assert messages == {
        4: ("duplicate", "same as row 2"),
        5: ("conflict", "Rs 2,500.00 but row 3 says Rs 2,000.00"),
        6: ("rejected", "Invalid email"),
        8: ("valid", "Phone is missing"),
        9: ("rejected", "Date does not exist (31/02/2026)"),
        12: ("valid", "Same phone and email as Ali Khan"),
        13: ("rejected", "Phone number too short"),
        14: ("rejected", "Amount contains the letter O"),
        16: ("valid", "Amount is 0"),
        19: ("rejected", "Missing invoice number"),
    }
    assert len({id(r.customer) for r in checked.results if r.customer}) == 12


def test_all_problems_of_one_row_are_shown_together():
    [result] = check({"invoice_no": "", "phone": "0300", "amount": "1,50", "status": "done"})
    assert result.result == "rejected"
    assert result.message == (
        "Missing invoice number; Phone number too short; "
        "The comma in the amount is not clear (1,50); Unknown status (done)"
    )


def test_blank_email_is_a_warning():
    [result] = check({"email": ""})
    assert (result.result, result.message) == ("valid", "Email is missing")


# --- Duplicates -------------------------------------------------------------


@pytest.mark.parametrize(
    "same",
    [
        {},
        {"invoice_no": "inv-1"},
        {"customer_name": "ALI  KHAN"},
        {"phone": "+92 300 1234567"},
        {"email": "ALI@example.com"},
        {"invoice_date": "2026-12-01"},
        {"amount": "Rs. 500.00"},
        {"payment_method": "CASH"},
        {"status": "Paid"},
    ],
)
def test_the_same_details_written_in_another_way_are_a_duplicate(same):
    assert kinds({}, same) == ["valid", "duplicate"]


def test_a_new_payment_method_in_other_capitals_is_a_duplicate():
    assert kinds({"payment_method": "Cheque"}, {"payment_method": "cheque"}) == ["valid", "duplicate"]


def test_a_refund_is_the_same_with_or_without_brackets():
    first, second = check(
        {"amount": "(500)", "status": "refunded"}, {"amount": "500", "status": "refunded"}
    )
    assert second.result == "duplicate"
    assert first.details == second.details
    assert first.details.amount == 500  # always stored as a positive number


# --- Conflicts --------------------------------------------------------------


@pytest.mark.parametrize(
    "change, message",
    [
        ({"customer_name": "Sara"}, "Customer Sara but row 2 says Ali Khan"),
        ({"phone": "03219876543"}, "Phone +92 321 9876543 but row 2 says +92 300 1234567"),
        ({"phone": ""}, "Phone blank but row 2 says +92 300 1234567"),
        ({"email": "new@example.com"}, "Email new@example.com but row 2 says ali@example.com"),
        ({"invoice_date": "02/12/2026"}, "Date 02/12/2026 but row 2 says 01/12/2026"),
        ({"amount": "600"}, "Rs 600.00 but row 2 says Rs 500.00"),
        ({"payment_method": "Card"}, "Method Card but row 2 says Cash"),
        ({"status": "pending"}, "Status Pending but row 2 says Paid"),
    ],
)
def test_one_different_detail_is_a_conflict(change, message):
    _, result = check({}, change)
    assert (result.result, result.message) == ("conflict", message)


def test_the_same_conflict_twice_in_one_file_is_counted_but_created_once():
    results = check({}, {"amount": "600"}, {"amount": "600"}, {"amount": "700"})
    assert [r.result for r in results] == ["valid", "conflict", "conflict", "conflict"]
    assert [r.is_new_conflict for r in results] == [False, True, False, True]


def test_a_rejected_row_does_not_count_as_already_there():
    assert kinds({"phone": "0300"}, {}) == ["rejected", "valid"]


# --- One customer -----------------------------------------------------------


def number_of_customers(*rows):
    """Each row gets its own invoice number, so every row is valid."""
    rows = [{"invoice_no": f"INV-{number}", **row} for number, row in enumerate(rows)]
    return len({id(result.customer) for result in check(*rows)})


def test_two_ways_to_write_a_phone_are_one_customer():
    rows = [{"phone": "0300-1234567", "email": ""}, {"phone": "+92 300 1234567", "email": ""}]
    assert number_of_customers(*rows) == 1


def test_same_email_is_one_customer_only_if_a_phone_is_missing():
    assert number_of_customers({"phone": ""}, {"phone": "0300-1234567"}) == 1
    assert number_of_customers({"phone": "0300-1234567"}, {"phone": ""}) == 1
    # Two different phones are two different customers, even with the same email.
    assert number_of_customers({"phone": "0300-1234567"}, {"phone": "0321-9876543"}) == 2


def test_without_phone_and_email_we_never_guess_that_two_customers_are_the_same():
    assert number_of_customers({"phone": "", "email": ""}, {"phone": "", "email": ""}) == 2


def test_the_phone_wins_over_the_email():
    first, second, third = check(
        {"invoice_no": "A", "phone": "0300-1111111", "email": "one@example.com"},
        {"invoice_no": "B", "phone": "0300-2222222", "email": "two@example.com"},
        {"invoice_no": "C", "phone": "0300-2222222", "email": "one@example.com"},
    )
    assert third.customer is second.customer
    assert third.customer is not first.customer


def test_each_invoice_keeps_its_own_written_name():
    first, second = check({"invoice_no": "A"}, {"invoice_no": "B", "customer_name": "Ahmed Ali"})
    assert first.customer is second.customer
    assert second.details.customer_name == "Ahmed Ali"
    assert second.message == "Same phone and email as Ali Khan"

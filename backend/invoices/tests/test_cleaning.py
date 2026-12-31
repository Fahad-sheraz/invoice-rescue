"""Every rule for one value: phone, date, amount, email, method and status."""
from datetime import date
from decimal import Decimal

import pytest

from invoices.services import cleaning
from invoices.services.cleaning import CleaningError


def reason(clean, value):
    """Clean a bad value and return the reason that the admin would see."""
    with pytest.raises(CleaningError) as error:
        clean(value)
    return str(error.value)


# --- Text -------------------------------------------------------------------


def test_text_is_trimmed_and_repeated_spaces_become_one():
    assert cleaning.clean_text("  Ali   Khan \t") == "Ali Khan"


def test_the_quote_from_our_own_export_is_removed_again():
    assert cleaning.clean_text("'=SUM(A1)") == "=SUM(A1)"
    assert cleaning.clean_text("'Abbas") == "'Abbas"  # a normal quote stays


def test_invoice_number_is_upper_case_and_required():
    assert cleaning.clean_invoice_no(" inv-1001 ") == "INV-1001"
    assert reason(cleaning.clean_invoice_no, "  ") == "Missing invoice number"


def test_customer_name_keeps_its_capital_letters_and_is_required():
    assert cleaning.clean_customer_name(" ali  KHAN ") == "ali KHAN"
    assert reason(cleaning.clean_customer_name, "") == "Missing customer name"


def test_a_text_that_does_not_fit_in_the_database_is_refused():
    assert "too long" in reason(cleaning.clean_invoice_no, "X" * 51)
    assert "too long" in reason(cleaning.clean_customer_name, "X" * 201)


# --- Email ------------------------------------------------------------------


def test_email_is_lower_case_and_may_be_blank():
    assert cleaning.clean_email(" Ali@Example.com ") == "ali@example.com"
    assert cleaning.clean_email("  ") == ""


@pytest.mark.parametrize(
    "value", ["bilal@@example.com", "ali", "ali@", "@example.com", "ali@localhost", "a b@example.com"]
)
def test_wrong_email_is_refused(value):
    assert reason(cleaning.clean_email, value) == "Invalid email"


# --- Phone ------------------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [
        "03001234567",
        "+923001234567",
        "923001234567",
        "00923001234567",
        "3001234567",
        "0300-1234567",
        "+92 300 1234567",
        "(0300) 123.45.67",
        "  0300 - 123 4567 ",
    ],
)
def test_every_way_to_write_a_phone_gives_the_same_number(value):
    assert cleaning.clean_phone(value) == "+923001234567"


def test_phone_may_be_blank():
    assert cleaning.clean_phone("   ") == ""


@pytest.mark.parametrize(
    "value, expected",
    [
        ("0300-123", "Phone number too short"),
        ("0300-12345678", "Phone number too long"),
        ("042-35761234", "Not a Pakistani mobile number"),
        ("+1 212 555 0100", "Not a Pakistani mobile number"),
        ("+92 0300 1234567", "Not a Pakistani mobile number"),
        ("0300-12E4567", "Not a phone number (0300-12E4567)"),
        ("no phone", "Not a phone number (no phone)"),
        ("0300+1234567", "Not a phone number (0300+1234567)"),
    ],
)
def test_wrong_phone_is_refused(value, expected):
    assert reason(cleaning.clean_phone, value) == expected


# --- Date -------------------------------------------------------------------


@pytest.mark.parametrize(
    "value, expected",
    [
        ("12/11/2026", date(2026, 11, 12)),  # day first: 12 November, not 11 December
        ("2026-12-02", date(2026, 12, 2)),
        ("12 Dec 2026", date(2026, 12, 12)),
        ("5 jan 2027", date(2027, 1, 5)),
        ("29/02/2028", date(2028, 2, 29)),  # a leap year
    ],
)
def test_good_dates(value, expected):
    assert cleaning.clean_date(value) == expected


@pytest.mark.parametrize("value", ["31/02/2026", "29/02/2026", "12/13/2026", "2026-02-30", "31 Nov 2026"])
def test_a_date_that_does_not_exist_is_refused(value):
    assert reason(cleaning.clean_date, value) == f"Date does not exist ({value})"


@pytest.mark.parametrize("value", ["12-11-2026", "2026/12/02", "12/11/26", "12 December 2026", "tomorrow"])
def test_a_date_in_another_format_is_refused(value):
    assert reason(cleaning.clean_date, value) == f"Date is not in a known format ({value})"


def test_date_is_required():
    assert reason(cleaning.clean_date, "") == "Missing date"


# --- Amount -----------------------------------------------------------------


@pytest.mark.parametrize(
    "value, expected",
    [
        ("2000", "2000.00"),
        ("Rs 1,250.50", "1250.50"),
        ("Rs. 900", "900.00"),
        ("Rs900", "900.00"),
        ("PKR 900", "900.00"),
        ("pkr 900", "900.00"),
        ("(500)", "-500.00"),
        ("-500", "-500.00"),
        ("Rs (500)", "-500.00"),
        ("-Rs 500", "-500.00"),
        ("1,25,000", "125000.00"),  # Pakistani commas
        ("12,34,56,789.5", "123456789.50"),
        ("125,000", "125000.00"),
        ("1,234,567.89", "1234567.89"),
        ("0", "0.00"),
        ("0.00", "0.00"),
    ],
)
def test_good_amounts(value, expected):
    amount = cleaning.clean_amount(value)
    assert isinstance(amount, Decimal)  # never a float
    assert amount == Decimal(expected)


@pytest.mark.parametrize(
    "value, expected",
    [
        ("1,00O", "Amount contains the letter O"),
        ("10o", "Amount contains the letter O"),
        ("1,50", "The comma in the amount is not clear (1,50)"),
        ("1,2345", "The comma in the amount is not clear (1,2345)"),
        ("1,25,00", "The comma in the amount is not clear (1,25,00)"),
        ("10.505", "Amount has more than 2 decimals (10.505)"),
        ("10.500", "Amount has more than 2 decimals (10.500)"),
        ("-(500)", "Amount has two minus signs (-(500))"),
        ("free", "Amount is not a clear number (free)"),
        ("$500", "Amount is not a clear number ($500)"),
        ("1 000", "Amount is not a clear number (1 000)"),
        ("NaN", "Amount is not a clear number (NaN)"),
        ("1e5", "Amount is not a clear number (1e5)"),
        ("", "Missing amount"),
        ("99999999999", "Amount is too big"),
    ],
)
def test_bad_amounts_are_refused_and_never_guessed(value, expected):
    assert reason(cleaning.clean_amount, value) == expected


def test_only_a_refund_may_be_negative():
    assert cleaning.make_positive(Decimal("-500"), "refunded") == Decimal("500")
    assert cleaning.make_positive(Decimal("500"), "refunded") == Decimal("500")
    for status in ("paid", "pending", "cancelled"):
        with pytest.raises(CleaningError, match="only allowed for a refund"):
            cleaning.make_positive(Decimal("-500"), status)


# --- Payment method and status ----------------------------------------------


@pytest.mark.parametrize(
    "value, expected",
    [
        ("cash", "Cash"),
        ("CARD", "Card"),
        ("Bank", "Bank Transfer"),
        ("bank  transfer", "Bank Transfer"),
        ("jazzcash", "JazzCash"),
        ("Easypaisa", "EasyPaisa"),
        ("Cheque", "Cheque"),  # a new method is kept as written
    ],
)
def test_payment_methods(value, expected):
    assert cleaning.clean_payment_method(value) == expected


def test_payment_method_is_required():
    assert reason(cleaning.clean_payment_method, " ") == "Missing payment method"


@pytest.mark.parametrize(
    "value, expected",
    [
        ("Paid", "paid"),
        ("PENDING", "pending"),
        (" refunded ", "refunded"),
        ("cancelled", "cancelled"),
        ("Canceled", "cancelled"),
    ],
)
def test_statuses(value, expected):
    assert cleaning.clean_status(value) == expected


def test_unknown_or_missing_status_is_refused():
    assert reason(cleaning.clean_status, "done") == "Unknown status (done)"
    assert reason(cleaning.clean_status, "") == "Missing status"

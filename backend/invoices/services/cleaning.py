"""Cleaning rules for one value at a time.

Each function takes the text from the CSV file and returns the clean value.
If the text breaks a rule, the function raises CleaningError with a reason for the admin.
We never guess: a value that is not clear is refused.

There is no database here, so every rule is easy to test.
"""
import re
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator


class CleaningError(Exception):
    """A value breaks a rule. The message is shown to the admin."""


# --- Text -------------------------------------------------------------------


def clean_text(value):
    """Trim both ends and turn repeated spaces into one space."""
    text = " ".join(value.split())
    # Our own CSV downloads put ' in front of text that Excel could run as a formula (see exports.py).
    # We take it away again here, so our own export never looks different from the saved invoice.
    if re.match(r"'\s*[=+\-@]", text):
        text = text[1:].strip()
    return text


def check_length(text, limit, label):
    """The database columns have a fixed size. One text that is too long would stop the whole import."""
    if len(text) > limit:
        raise CleaningError(f"{label} is too long (the limit is {limit} characters)")
    return text


def clean_invoice_no(value):
    # Upper case, so "inv-1001" and "INV-1001" are the same invoice.
    text = clean_text(value).upper()
    if not text:
        raise CleaningError("Missing invoice number")
    return check_length(text, 50, "Invoice number")


def clean_customer_name(value):
    text = clean_text(value)
    if not text:
        raise CleaningError("Missing customer name")
    return check_length(text, 200, "Customer name")


# --- Email ------------------------------------------------------------------

# Django also accepts "name@localhost". That is never a real customer, so the allowlist is empty.
check_email = EmailValidator(allowlist=[])


def clean_email(value):
    """Return the email in lower case. A blank email is allowed."""
    text = clean_text(value).lower()
    if not text:
        return ""
    try:
        check_email(text)
    except ValidationError:
        raise CleaningError("Invalid email")
    return check_length(text, 254, "Email")


# --- Phone ------------------------------------------------------------------

# The longer codes come first, because "0092..." also starts with "0".
PHONE_PREFIXES = ["+92", "0092", "92", "0"]


def clean_phone(value):
    """Return a Pakistani mobile number as +923XXXXXXXXX. A blank phone is allowed."""
    text = clean_text(value)
    if not text:
        return ""
    number = re.sub(r"[\s.()\[\]–—-]", "", text)  # spaces, dots, brackets and dashes
    if not re.fullmatch(r"\+?[0-9]+", number):
        raise CleaningError(f"Not a phone number ({text})")

    mobile = remove_phone_prefix(number)
    # What is left must look like 3XXXXXXXXX: a 3 and nine more digits.
    if not mobile.startswith("3"):
        raise CleaningError("Not a Pakistani mobile number")
    if len(mobile) < 10:
        raise CleaningError("Phone number too short")
    if len(mobile) > 10:
        raise CleaningError("Phone number too long")
    return "+92" + mobile


def remove_phone_prefix(phone):
    """Turn 0300..., 92300..., 0092300... and +92300... into 300..."""
    for prefix in PHONE_PREFIXES:
        if phone.startswith(prefix):
            return phone[len(prefix):]
    return phone


# --- Date -------------------------------------------------------------------

DATE_PATTERNS = [
    r"(?P<day>[0-9]{1,2})/(?P<month>[0-9]{1,2})/(?P<year>[0-9]{4})",  # 31/12/2026, always day first
    r"(?P<year>[0-9]{4})-(?P<month>[0-9]{1,2})-(?P<day>[0-9]{1,2})",  # 2026-12-31
    r"(?P<day>[0-9]{1,2}) (?P<month>[A-Za-z]{3}) (?P<year>[0-9]{4})",  # 31 Dec 2026
]
MONTH_NAMES = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def clean_date(value):
    text = clean_text(value)
    if not text:
        raise CleaningError("Missing date")
    for pattern in DATE_PATTERNS:
        match = re.fullmatch(pattern, text)
        if match:
            return build_date(text, match["day"], match["month"], match["year"])
    raise CleaningError(f"Date is not in a known format ({text})")


def build_date(text, day, month, year):
    if month.lower() in MONTH_NAMES:
        month = MONTH_NAMES.index(month.lower()) + 1
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        # For example 31/02/2026. We refuse it, because we cannot know which day was meant.
        raise CleaningError(f"Date does not exist ({text})")


# --- Amount -----------------------------------------------------------------

# The three ways to write a whole number that nobody can misunderstand.
PLAIN = r"[0-9]+"  # 125000
COMMAS_WESTERN = r"[1-9][0-9]{0,2}(,[0-9]{3})+"  # 125,000
COMMAS_PAKISTANI = r"[1-9][0-9]?(,[0-9]{2})*,[0-9]{3}"  # 1,25,000
CLEAR_NUMBER = rf"({PLAIN}|{COMMAS_WESTERN}|{COMMAS_PAKISTANI})(\.(?P<decimals>[0-9]+))?"

LARGEST_AMOUNT = Decimal("9999999999.99")  # the biggest number that fits in the database column


def clean_amount(value):
    """Return the amount as a Decimal. It is negative if it was written as -500 or (500).

    Decimal, never float, because a float cannot hold money exactly.
    """
    original = clean_text(value)
    if not original:
        # A blank amount is not the same as 0, so we do not save it as 0.
        raise CleaningError("Missing amount")

    text, minus_first = remove_minus(original)  # -500, (500), -Rs 500, (Rs 500)
    text = re.sub(r"^(rs\.?|pkr)\s*", "", text, flags=re.IGNORECASE)  # Rs 500, Rs. 500, PKR 500
    text, minus_second = remove_minus(text)  # Rs -500, Rs (500)
    if minus_first and minus_second:
        raise CleaningError(f"Amount has two minus signs ({original})")

    amount = read_number(text, original)
    return -amount if minus_first or minus_second else amount


def remove_minus(text):
    """Return the text without its minus or brackets, and True if there was one."""
    if text.startswith("(") and text.endswith(")"):
        return text[1:-1].strip(), True
    if text.startswith("-"):
        return text[1:].strip(), True
    return text, False


def read_number(text, original):
    """Turn text like 1,250.50 into a Decimal, or say exactly why we cannot."""
    if re.fullmatch(r"[0-9.,]*[oO][0-9.,oO]*", text):
        raise CleaningError("Amount contains the letter O")

    match = re.fullmatch(CLEAR_NUMBER, text)
    if not match:
        if re.fullmatch(r"[0-9.,]*,[0-9.,]*", text):
            raise CleaningError(f"The comma in the amount is not clear ({original})")
        raise CleaningError(f"Amount is not a clear number ({original})")
    if len(match["decimals"] or "") > 2:
        raise CleaningError(f"Amount has more than 2 decimals ({original})")

    amount = Decimal(text.replace(",", ""))
    if amount > LARGEST_AMOUNT:
        raise CleaningError("Amount is too big")
    return amount.quantize(Decimal("0.01"))


def make_positive(amount, status):
    """We always store a positive number. The status says if it is a refund."""
    if amount < 0 and status != "refunded":
        raise CleaningError("A negative amount is only allowed for a refund")
    return abs(amount)


# --- Payment method and status ----------------------------------------------

PAYMENT_METHODS = {
    "cash": "Cash",
    "card": "Card",
    "bank": "Bank Transfer",
    "bank transfer": "Bank Transfer",
    "jazzcash": "JazzCash",
    "easypaisa": "EasyPaisa",
}

STATUSES = {
    "paid": "paid",
    "pending": "pending",
    "refunded": "refunded",
    "cancelled": "cancelled",
    "canceled": "cancelled",
}


def clean_payment_method(value):
    text = clean_text(value)
    if not text:
        raise CleaningError("Missing payment method")
    # A method we do not know, for example "Cheque", is kept as written.
    method = PAYMENT_METHODS.get(text.lower(), text)
    return check_length(method, 50, "Payment method")


def clean_status(value):
    text = clean_text(value)
    if not text:
        raise CleaningError("Missing status")
    if text.lower() not in STATUSES:
        raise CleaningError(f"Unknown status ({text})")
    return STATUSES[text.lower()]

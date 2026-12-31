"""Decides what happens to each CSV row: valid, duplicate, conflict or rejected.

Nothing here reads or writes the database. The caller tells us what is already saved.
So the preview and the real import always follow exactly the same rules.
"""
import hashlib
from dataclasses import asdict, dataclass, field
from datetime import date
from decimal import Decimal

from . import cleaning
from .cleaning import CleaningError
from .customers import KnownCustomer, describe_shared_customer
from .formatting import format_date, format_money, format_phone

VALID = "valid"
DUPLICATE = "duplicate"
CONFLICT = "conflict"
REJECTED = "rejected"


@dataclass(frozen=True)
class InvoiceDetails:
    """The clean values of one invoice."""

    invoice_no: str
    customer_name: str
    phone: str
    email: str
    invoice_date: date
    amount: Decimal
    payment_method: str
    status: str

    def to_json(self):
        """Only text, so an amount or a date can be saved as JSON without losing anything."""
        return {name: str(value) for name, value in asdict(self).items()}

    @classmethod
    def from_json(cls, saved):
        return cls(
            **{
                **saved,
                "invoice_date": date.fromisoformat(saved["invoice_date"]),
                "amount": Decimal(saved["amount"]),
            }
        )


@dataclass
class KnownInvoice:
    """What we already know about one invoice number."""

    details: InvoiceDetails
    source: str  # "row 3", or "the saved invoice" if it is in the database
    known_versions: set  # fingerprints we have already dealt with
    open_conflicts: set = field(default_factory=set)  # fingerprints that wait for the admin


@dataclass
class RowResult:
    row: object  # the CsvRow from csv_file.py
    result: str  # valid, duplicate, conflict or rejected
    message: str = ""  # the reason or the warning
    details: InvoiceDetails | None = None
    customer: KnownCustomer | None = None  # only for valid rows
    is_new_conflict: bool = False  # False if the same conflict is already waiting


# --- Step 1: clean the row --------------------------------------------------

CLEANERS = {
    "invoice_no": cleaning.clean_invoice_no,
    "customer_name": cleaning.clean_customer_name,
    "phone": cleaning.clean_phone,
    "email": cleaning.clean_email,
    "invoice_date": cleaning.clean_date,
    "amount": cleaning.clean_amount,
    "payment_method": cleaning.clean_payment_method,
    "status": cleaning.clean_status,
}


def clean_row(row):
    """Return (clean details, problems). We collect all problems, so the admin sees them together."""
    if row.problem:
        return None, [row.problem]

    clean = {}
    problems = []
    for column, clean_value in CLEANERS.items():
        try:
            clean[column] = clean_value(row.values[column])
        except CleaningError as error:
            problems.append(str(error))

    if "amount" in clean and "status" in clean:
        try:
            clean["amount"] = cleaning.make_positive(clean["amount"], clean["status"])
        except CleaningError as error:
            problems.append(str(error))

    if problems:
        return None, problems
    return InvoiceDetails(**clean), []


# --- Step 2: compare versions of the same invoice ---------------------------

FIELD_LABELS = {
    "customer_name": "Customer",
    "phone": "Phone",
    "email": "Email",
    "invoice_date": "Date",
    "amount": "Amount",
    "payment_method": "Method",
    "status": "Status",
}


def comparable(details):
    """The details as we compare them. Capital letters in names and methods do not matter."""
    return {
        "customer_name": details.customer_name.lower(),
        "phone": details.phone,
        "email": details.email,
        "invoice_date": details.invoice_date.isoformat(),
        "amount": f"{details.amount:.2f}",
        "payment_method": details.payment_method.lower(),
        "status": details.status,
    }


def fingerprint(details):
    """A short code for one version of an invoice. The same details always give the same code."""
    # Clean values never contain a line break, so two different versions cannot look the same.
    text = "\n".join(comparable(details).values())
    return hashlib.sha256(text.encode()).hexdigest()


def different_fields(old, new):
    old_values = comparable(old)
    new_values = comparable(new)
    return [name for name in FIELD_LABELS if old_values[name] != new_values[name]]


def show_field(details, name):
    """One value as the admin should see it."""
    value = getattr(details, name)
    if name == "amount":
        return format_money(value)
    if name == "invoice_date":
        return format_date(value)
    if name == "phone":
        return format_phone(value) or "blank"
    if name == "status":
        return value.capitalize()
    return value or "blank"


def describe_conflict(known, new):
    """For example: Rs 2,500.00 but row 3 says Rs 2,000.00"""
    parts = []
    for name in different_fields(known.details, new):
        label = "" if name == "amount" else FIELD_LABELS[name] + " "
        old_value = show_field(known.details, name)
        parts.append(f"{label}{show_field(new, name)} but {known.source} says {old_value}")
    return "; ".join(parts)


# --- Step 3: decide ---------------------------------------------------------


def classify_rows(rows, known_invoices, customers):
    """Check the rows from top to bottom.

    known_invoices is a dictionary: invoice number -> KnownInvoice.
    customers is a CustomerBook.
    A valid row is added to both, so the rows below it see it as "already there".
    """
    return [classify_row(row, known_invoices, customers) for row in rows]


def classify_row(row, known_invoices, customers):
    details, problems = clean_row(row)
    if problems:
        return RowResult(row, REJECTED, "; ".join(problems))

    known = known_invoices.get(details.invoice_no)
    if known is None:
        return accept_new_invoice(row, details, known_invoices, customers)

    version = fingerprint(details)
    if version in known.known_versions:
        is_current = version == fingerprint(known.details)
        message = f"same as {known.source}" if is_current else "an earlier version, already checked"
        return RowResult(row, DUPLICATE, message, details)

    is_new_conflict = version not in known.open_conflicts
    known.open_conflicts.add(version)
    message = describe_conflict(known, details)
    return RowResult(row, CONFLICT, message, details, is_new_conflict=is_new_conflict)


def accept_new_invoice(row, details, known_invoices, customers):
    warnings = find_warnings(details, customers)
    customer = customers.find_or_add(details.customer_name, details.phone, details.email)
    known_invoices[details.invoice_no] = KnownInvoice(
        details=details,
        source=f"row {row.number}",
        known_versions={fingerprint(details)},
    )
    return RowResult(row, VALID, "; ".join(warnings), details, customer)


def find_warnings(details, customers):
    """Things the admin should know. The row is still imported."""
    warnings = []
    if not details.phone:
        warnings.append("Phone is missing")
    if not details.email:
        warnings.append("Email is missing")
    if details.amount == 0:
        warnings.append("Amount is 0")
    customer = customers.find(details.phone, details.email)
    shared = describe_shared_customer(
        customer, details.customer_name, details.phone, details.email
    )
    if shared:
        warnings.append(shared)
    return warnings

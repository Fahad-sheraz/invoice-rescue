"""Needs Review: saved invoices with a missing phone or a zero amount."""
from django.db.models import Q

from .changes import change_invoice, write_history
from .cleaning import CleaningError, check_length, clean_amount, clean_phone, clean_text, make_positive
from ..models import Invoice
from .saved_data import one_save_at_a_time

PHONE_IS_MISSING = Q(phone="")
AMOUNT_IS_ZERO = Q(amount=0, zero_confirmed=False)


class FixProblem(Exception):
    """The fix cannot be saved. errors is a dictionary: field name -> message."""

    def __init__(self, errors):
        super().__init__("The fix cannot be saved")
        self.errors = errors


class AlreadyFixed(Exception):
    """The invoice does not need a review any more."""


def invoices_to_review():
    return Invoice.objects.filter(PHONE_IS_MISSING | AMOUNT_IS_ZERO).order_by("invoice_no")


def phone_is_missing(invoice):
    return invoice.phone == ""


def amount_is_zero(invoice):
    return invoice.amount == 0 and not invoice.zero_confirmed


def fix_invoice(invoice_id, user, phone="", amount="", really_zero=False, note=""):
    """Save a fix. phone and amount are the texts that the admin typed.

    An invoice can have both problems. Then the admin may fix one now and the other one later.
    """
    with one_save_at_a_time():
        invoice = Invoice.objects.get(id=invoice_id)
        if not phone_is_missing(invoice) and not amount_is_zero(invoice):
            raise AlreadyFixed

        note, new_values = read_fix(invoice, phone, amount, really_zero, note)
        if new_values:
            change_invoice(invoice, user, note, **new_values)
        if amount_is_zero(invoice) and really_zero:
            confirm_zero(invoice, user, note)


def read_fix(invoice, phone, amount, really_zero, note):
    """Clean what the admin typed, with the same rules as an import. Return (note, new values)."""
    errors = {}
    new_values = {}

    if phone_is_missing(invoice) and clean_text(phone):
        try:
            new_values["phone"] = clean_phone(phone)
        except CleaningError as error:
            errors["phone"] = str(error)

    if amount_is_zero(invoice) and clean_text(amount) and not really_zero:
        try:
            new_values["amount"] = read_new_amount(amount, invoice.status)
        except CleaningError as error:
            errors["amount"] = str(error)

    try:
        note = check_length(clean_text(note), 500, "Note")
    except CleaningError as error:
        errors["note"] = str(error)

    if not errors and not new_values and not (amount_is_zero(invoice) and really_zero):
        errors = ask_for_missing_values(invoice)
    if errors:
        raise FixProblem(errors)
    return note, new_values


def read_new_amount(text, status):
    amount = make_positive(clean_amount(text), status)
    if amount == 0:
        raise CleaningError('This is still 0. If that is right, choose "Amount is really 0"')
    return amount


def ask_for_missing_values(invoice):
    errors = {}
    if phone_is_missing(invoice):
        errors["phone"] = "Please type the phone number"
    if amount_is_zero(invoice):
        errors["amount"] = 'Please type the amount, or choose "Amount is really 0"'
    return errors


def confirm_zero(invoice, user, note):
    """The amount stays 0. The history shows that a person checked it."""
    invoice.zero_confirmed = True
    invoice.save()
    text = "Confirmed: the amount is really 0"
    details = invoice.details
    write_history(invoice, "amount", details, details, user, f"{text}. {note}" if note else text)

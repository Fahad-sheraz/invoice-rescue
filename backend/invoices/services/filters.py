"""Finds invoices. The dashboard, the invoice list and the export all use filter_invoices().

Because they share this one function, their numbers always match.
"""
import re

from django.db.models import Min, Q
from django.db.models.functions import Lower

from .cleaning import clean_text, remove_phone_prefix
from .formatting import format_month
from ..models import Invoice

# What the admin can choose -> the statuses in the database.
STATUS_CHOICES = {
    "paid": ["paid"],
    "pending": ["pending"],
    "refunded": ["refunded"],
    "cancelled": ["cancelled"],
    "net": ["paid", "refunded"],  # Net collected = paid minus refunds
}


class FilterProblem(Exception):
    """The web address contains a filter that we do not know."""


def check_filters(status="", method="", month="", search=""):
    """A wrong filter must not be ignored, or the admin would see a wrong total without knowing it."""
    if status and status not in STATUS_CHOICES:
        raise FilterProblem("This status filter does not exist.")
    if month and not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month):
        raise FilterProblem("This month filter is not correct.")


def filter_invoices(status="", method="", month="", search=""):
    """Return the invoices that match all filters together. An empty filter means: everything."""
    invoices = Invoice.objects.all()
    if status:
        invoices = invoices.filter(status__in=STATUS_CHOICES[status])
    if method:
        invoices = invoices.filter(payment_method__iexact=method)
    if month:
        year, number = month.split("-")
        invoices = invoices.filter(invoice_date__year=int(year), invoice_date__month=int(number))
    if clean_text(search):
        invoices = invoices.filter(matches_search(clean_text(search)))
    return invoices.order_by("invoice_no")


def matches_search(text):
    matches = Q(invoice_no__icontains=text) | Q(customer_name__icontains=text)
    phone = re.sub(r"[\s.()-]", "", text)
    if re.fullmatch(r"\+?[0-9]+", phone):
        # A part of the number, for example the last 4 digits.
        matches |= Q(phone__contains=phone)
        # The start of the number in any format: 0300..., 92300... and +92300... are all the same.
        start = remove_phone_prefix(phone)
        if start:
            matches |= Q(phone__startswith="+92" + start)
    return matches


def filter_choices():
    """The payment methods and months that the admin can choose above the invoice list."""
    methods = Invoice.objects.values(key=Lower("payment_method")).annotate(name=Min("payment_method"))
    months = Invoice.objects.dates("invoice_date", "month", order="DESC")
    return {
        "methods": sorted(row["name"] for row in methods),
        "months": [
            {"value": day.isoformat()[:7], "name": format_month(day.isoformat()[:7])} for day in months
        ],
    }

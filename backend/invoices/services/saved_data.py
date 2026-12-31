"""Reads what is already saved, in the form that classify.py and customers.py need."""
from contextlib import contextmanager

from django.db import connection, transaction

from .classify import KnownInvoice
from .cleaning import clean_text
from .customers import CustomerBook, KnownCustomer
from ..models import Conflict, Customer, Invoice

SAVE_LOCK = 1  # any number works, as long as everyone uses the same one


@contextmanager
def one_save_at_a_time():
    """Everything inside is saved together or not at all, and nobody else can save in between.

    Without the lock, two imports at the same moment could both think that an invoice is new.
    PostgreSQL gives the lock back by itself at the end of the transaction.
    """
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [SAVE_LOCK])
        yield


def load_known_invoices(rows):
    """Return invoice number -> KnownInvoice, for the invoice numbers in this file."""
    numbers = {clean_text(row.values.get("invoice_no", "")).upper() for row in rows}
    saved = Invoice.objects.filter(invoice_no__in=numbers).prefetch_related("versions", "conflicts")
    return {
        invoice.invoice_no: KnownInvoice(
            details=invoice.details,
            source="the saved invoice",
            known_versions={version.fingerprint for version in invoice.versions.all()},
            open_conflicts={
                conflict.fingerprint
                for conflict in invoice.conflicts.all()
                if conflict.decision == Conflict.Decision.OPEN
            },
        )
        for invoice in saved
    }


def load_customers():
    """Return the CustomerBook with every saved customer, the oldest first."""
    return CustomerBook(
        KnownCustomer(name=saved.name, phone=saved.phone or "", email=saved.email, id=saved.id)
        for saved in Customer.objects.order_by("id")
    )


def save_customers(customers):
    """Save new customers, and customers whose blank phone or email was filled in."""
    new = [customer for customer in customers if customer.id is None]
    saved = Customer.objects.bulk_create(
        [Customer(name=c.name, phone=c.phone or None, email=c.email) for c in new], batch_size=1000
    )
    for customer, row in zip(new, saved):
        customer.id = row.id

    for customer in customers:
        if customer.has_new_details:
            Customer.objects.filter(id=customer.id).update(
                phone=customer.phone or None, email=customer.email
            )

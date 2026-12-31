"""Changes a saved invoice. Every change is written to the history."""
from dataclasses import replace

from django.utils import timezone

from .classify import FIELD_LABELS, fingerprint, show_field
from ..models import Change, Conflict, Customer, InvoiceVersion
from .saved_data import load_customers, save_customers


def change_invoice(invoice, user, note, **new_values):
    """Save new values for an invoice and remember the old ones in the history."""
    old = invoice.details
    new = replace(old, **new_values)
    for field in FIELD_LABELS:
        if getattr(old, field) != getattr(new, field):
            write_history(invoice, field, old, new, user, note)
            setattr(invoice, field, getattr(new, field))

    if old.amount != new.amount:
        invoice.zero_confirmed = False  # that answer was about the old amount
    if (old.phone, old.email) != (new.phone, new.email):
        link_to_customer(invoice)
    invoice.save()

    remember_version(invoice, fingerprint(new))
    close_conflicts_that_are_now_the_same(invoice, old, user)


def write_history(invoice, field, old, new, user, note):
    Change.objects.create(
        invoice=invoice,
        field=FIELD_LABELS[field],
        old_value=show_field(old, field),
        new_value=show_field(new, field),
        changed_by=user,
        note=note,
    )


def remember_version(invoice, version):
    """If an old file contains this version again, it is a duplicate and not a conflict."""
    InvoiceVersion.objects.get_or_create(invoice=invoice, fingerprint=version)


def link_to_customer(invoice):
    """The phone or email is different now, so the invoice may belong to another customer."""
    old_customer_id = invoice.customer_id
    customer = load_customers().find_or_add(invoice.customer_name, invoice.phone, invoice.email)
    save_customers([customer])
    invoice.customer_id = customer.id
    invoice.save()

    # A customer without invoices is only an empty entry. It could catch later invoices by mistake.
    # No client data is lost: every invoice keeps its own name, phone and email.
    Customer.objects.filter(id=old_customer_id, invoices=None).delete()


def close_conflicts_that_are_now_the_same(invoice, old, user):
    """After a change, the saved invoice can be equal to a version that waits in Conflicts."""
    invoice.conflicts.filter(
        decision=Conflict.Decision.OPEN, fingerprint=fingerprint(invoice.details)
    ).update(
        decision=Conflict.Decision.SAME_AFTER_FIX,
        old_details=old.to_json(),
        decided_by=user,
        decided_at=timezone.now(),
    )

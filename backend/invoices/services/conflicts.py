"""Saves the decision of the admin about a conflict."""
from dataclasses import asdict

from django.utils import timezone

from .changes import change_invoice, remember_version, write_history
from .classify import InvoiceDetails, different_fields, fingerprint, show_field
from ..models import Conflict
from .saved_data import one_save_at_a_time


class AlreadyDecided(Exception):
    """Somebody else, or another browser tab, was faster."""


def decide_conflict(conflict_id, decision, user):
    with one_save_at_a_time():
        conflict = Conflict.objects.select_related("invoice", "source_row").get(id=conflict_id)
        if conflict.decision != Conflict.Decision.OPEN:
            raise AlreadyDecided

        invoice = conflict.invoice
        old = invoice.details
        new = InvoiceDetails.from_json(conflict.new_details)

        conflict.decision = decision
        conflict.old_details = old.to_json()
        conflict.decided_by = user
        conflict.decided_at = timezone.now()
        conflict.save()

        # Both versions are known now, so importing one of them again is a duplicate.
        remember_version(invoice, fingerprint(old))
        remember_version(invoice, fingerprint(new))

        if decision == Conflict.Decision.USE_NEW:
            invoice.source_row = conflict.source_row
            change_invoice(invoice, user, "Conflict: used new", **asdict(new))
        else:
            # Nothing changes in the invoice, but the decision itself must be in the history.
            for field in different_fields(old, new):
                note = f"Conflict: kept old, the new row said {show_field(new, field)}"
                write_history(invoice, field, old, old, user, note)

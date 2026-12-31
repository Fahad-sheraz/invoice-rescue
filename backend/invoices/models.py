"""The database tables.

on_delete=PROTECT everywhere: PostgreSQL refuses to delete something that is still used,
so history can never disappear by accident.
"""
from dataclasses import fields

from django.conf import settings
from django.db import models
from django.db.models import F, Q

from .services.classify import InvoiceDetails


class Customer(models.Model):
    name = models.CharField(max_length=200)
    # Empty is saved as NULL, because many customers may have no phone but every phone must be unique.
    phone = models.CharField(max_length=13, null=True, unique=True)
    email = models.CharField(max_length=254, blank=True)


class ImportRun(models.Model):
    """One import of one file."""

    file_name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    header = models.JSONField()  # the original column names, for the error report
    empty_lines = models.PositiveIntegerField()
    total_rows = models.PositiveIntegerField()
    imported = models.PositiveIntegerField()
    skipped = models.PositiveIntegerField()
    conflicts = models.PositiveIntegerField()
    rejected = models.PositiveIntegerField()

    class Meta:
        constraints = [
            # No row may get lost: the database refuses an import if the counts do not add up.
            models.CheckConstraint(
                condition=Q(total_rows=F("imported") + F("skipped") + F("conflicts") + F("rejected")),
                name="every_row_is_counted",
            )
        ]


class ImportRow(models.Model):
    """One row of one import, exactly as it was in the file, and what happened to it."""

    import_run = models.ForeignKey(ImportRun, on_delete=models.PROTECT, related_name="rows")
    row_number = models.PositiveIntegerField()
    cells = models.JSONField()
    result = models.CharField(max_length=10)  # valid, duplicate, conflict or rejected
    message = models.TextField(blank=True)  # the reason or the warning


class Invoice(models.Model):
    invoice_no = models.CharField(max_length=50, unique=True)  # the last safety net against duplicates
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="invoices")
    customer_name = models.CharField(max_length=200)  # as written on this invoice
    phone = models.CharField(max_length=13, blank=True)
    email = models.CharField(max_length=254, blank=True)
    invoice_date = models.DateField(db_index=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)  # always positive, see status
    payment_method = models.CharField(max_length=50)
    status = models.CharField(max_length=10)
    zero_confirmed = models.BooleanField(default=False)  # the admin said: the amount is really 0
    source_row = models.ForeignKey(ImportRow, on_delete=models.PROTECT, related_name="+")

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(amount__gte=0), name="amount_is_never_negative")
        ]

    @property
    def details(self):
        """The same kind of object that classify.py uses, so both can be compared."""
        return InvoiceDetails(**{field.name: getattr(self, field.name) for field in fields(InvoiceDetails)})


class InvoiceVersion(models.Model):
    """A version of an invoice that we have already dealt with. See "known versions" in EXPLAIN.md."""

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="versions")
    fingerprint = models.CharField(max_length=64)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["invoice", "fingerprint"], name="each_version_only_once")
        ]


class Conflict(models.Model):
    """A row with a known invoice number but other details. It waits until the admin decides."""

    class Decision(models.TextChoices):
        OPEN = "", "Open"
        KEEP_OLD = "keep_old", "Kept old"
        USE_NEW = "use_new", "Used new"
        SAME_AFTER_FIX = "same_after_fix", "Same after a fix"  # nothing was left to decide

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="conflicts")
    source_row = models.ForeignKey(ImportRow, on_delete=models.PROTECT, related_name="+")
    fingerprint = models.CharField(max_length=64)
    new_details = models.JSONField()
    old_details = models.JSONField(null=True)  # what was saved at the moment of the decision
    decision = models.CharField(max_length=20, choices=Decision, blank=True, default=Decision.OPEN)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
    decided_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["invoice", "fingerprint"],
                condition=Q(decision=""),
                name="each_open_conflict_only_once",
            )
        ]


class Change(models.Model):
    """One line in the history: who changed what, and when. The app never edits or deletes these."""

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="changes")
    field = models.CharField(max_length=20)
    old_value = models.CharField(max_length=254)
    new_value = models.CharField(max_length=254)
    note = models.TextField(blank=True)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    changed_at = models.DateTimeField(auto_now_add=True)

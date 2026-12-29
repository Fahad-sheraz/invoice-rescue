"""Makes the two CSV downloads: the clean export and the error report."""
import csv
import io

from .classify import REJECTED
from .cleaning import CleaningError, clean_amount, clean_phone
from .csv_file import COLUMNS
from .formatting import format_phone

RISKY_STARTS = ("=", "+", "-", "@")


def safe_text(value):
    """Excel runs a text like =HYPERLINK(...) as a formula. A ' in front stops that.

    Normal phone numbers (+92...) and amounts (-500) stay as they are.
    """
    if not value.lstrip().startswith(RISKY_STARTS):
        return value
    if is_accepted(clean_phone, value) or is_accepted(clean_amount, value):
        return value
    return "'" + value


def is_accepted(clean, value):
    try:
        clean(value)
    except CleaningError:
        return False
    return True


def make_csv_file(header, rows):
    text = io.StringIO()
    writer = csv.writer(text)
    for row in [header, *rows]:
        writer.writerow([safe_text(str(value)) for value in row])
    # utf-8-sig adds a small mark at the start, so Excel shows letters like é and Urdu names correctly.
    return text.getvalue().encode("utf-8-sig")


def clean_export(invoices):
    """The same 8 columns as the client's file, so this file can be imported again."""
    rows = [
        [
            invoice.invoice_no,
            invoice.customer_name,
            format_phone(invoice.phone),
            invoice.email,
            invoice.invoice_date.isoformat(),
            f"{invoice.amount:.2f}",
            invoice.payment_method,
            invoice.status,
        ]
        for invoice in invoices
    ]
    return make_csv_file(COLUMNS, rows)


def error_report(run):
    """Every rejected row of one import: row number, the original columns and the reason."""
    rejected = run.rows.filter(result=REJECTED).order_by("row_number")
    # A broken row can be longer than the header. We make room for it, so no value is lost.
    width = max([len(run.header), *(len(row.cells) for row in rejected)])

    def fill(cells):
        return cells + [""] * (width - len(cells))

    rows = [[row.row_number, *fill(row.cells), row.message] for row in rejected]
    return make_csv_file(["row_number", *fill(run.header), "reason"], rows)

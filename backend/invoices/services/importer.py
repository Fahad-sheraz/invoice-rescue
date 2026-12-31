"""Checks an uploaded file from start to end, and saves an import."""
from collections import Counter
from dataclasses import asdict, dataclass

from .classify import CONFLICT, DUPLICATE, REJECTED, VALID, classify_rows, fingerprint
from .csv_file import CsvFile, read_csv_file
from ..models import Conflict, ImportRow, ImportRun, Invoice, InvoiceVersion
from .saved_data import load_customers, load_known_invoices, one_save_at_a_time, save_customers

BATCH = 1000  # how many rows we send to the database at once


class CountsChanged(Exception):
    """The data changed after the preview, so the admin must look again before we save."""

    def __init__(self, checked):
        super().__init__("The counts are different from the preview")
        self.checked = checked


@dataclass
class CheckedFile:
    file_name: str
    csv_file: CsvFile
    results: list  # one RowResult for every row

    @property
    def counts(self):
        found = Counter(result.result for result in self.results)
        return {name: found[name] for name in (VALID, DUPLICATE, CONFLICT, REJECTED)}


def check_file(file_name, data):
    """Read, clean and classify a file. This only reads the database, it saves nothing."""
    csv_file = read_csv_file(file_name, data)
    results = classify_rows(csv_file.rows, load_known_invoices(csv_file.rows), load_customers())
    return CheckedFile(file_name, csv_file, results)


def save_import(file_name, data, seen_counts, user):
    """Check the file again and save everything, or nothing at all.

    seen_counts are the four numbers that the admin saw in the preview.
    """
    with one_save_at_a_time():
        checked = check_file(file_name, data)
        if checked.counts != seen_counts:
            raise CountsChanged(checked)

        run = save_run(checked, user)
        saved_rows = save_rows(run, checked.results)
        save_new_invoices(checked.results, saved_rows)
        save_new_conflicts(checked.results, saved_rows)
        return run


def save_run(checked, user):
    return ImportRun.objects.create(
        file_name=checked.file_name,
        created_by=user,
        header=checked.csv_file.header,
        empty_lines=checked.csv_file.empty_lines,
        total_rows=len(checked.csv_file.rows),
        imported=checked.counts[VALID],
        skipped=checked.counts[DUPLICATE],
        conflicts=checked.counts[CONFLICT],
        rejected=checked.counts[REJECTED],
    )


def save_rows(run, results):
    """Save every row of the file, also the rejected ones. Return them by row number."""
    rows = ImportRow.objects.bulk_create(
        [
            ImportRow(
                import_run=run,
                row_number=result.row.number,
                cells=result.row.cells,
                result=result.result,
                message=result.message,
            )
            for result in results
        ],
        batch_size=BATCH,
    )
    return {row.row_number: row for row in rows}


def save_new_invoices(results, saved_rows):
    valid = [result for result in results if result.result == VALID]
    # Several invoices can share one customer object. By its id() we save each object only once.
    save_customers({id(result.customer): result.customer for result in valid}.values())

    invoices = Invoice.objects.bulk_create(
        [
            Invoice(
                **asdict(result.details),
                customer_id=result.customer.id,
                source_row=saved_rows[result.row.number],
            )
            for result in valid
        ],
        batch_size=BATCH,
    )
    InvoiceVersion.objects.bulk_create(
        [InvoiceVersion(invoice=invoice, fingerprint=fingerprint(invoice.details)) for invoice in invoices],
        batch_size=BATCH,
    )


def save_new_conflicts(results, saved_rows):
    """The saved invoice stays as it is. The new version waits in the Conflicts page."""
    new = [result for result in results if result.is_new_conflict]
    numbers = [result.details.invoice_no for result in new]
    invoices = {invoice.invoice_no: invoice for invoice in Invoice.objects.filter(invoice_no__in=numbers)}
    Conflict.objects.bulk_create(
        [
            Conflict(
                invoice=invoices[result.details.invoice_no],
                source_row=saved_rows[result.row.number],
                fingerprint=fingerprint(result.details),
                new_details=result.details.to_json(),
            )
            for result in new
        ],
        batch_size=BATCH,
    )

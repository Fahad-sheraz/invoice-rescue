"""Turns our Python objects into the JSON that React receives."""
from ..services.classify import (
    CONFLICT,
    DUPLICATE,
    FIELD_LABELS,
    REJECTED,
    VALID,
    InvoiceDetails,
    different_fields,
    show_field,
)
from ..services.cleaning import clean_text
from ..services.formatting import format_phone, format_time
from ..services.reviews import amount_is_zero, phone_is_missing
from ..services.totals import signed_amount


def preview_as_json(checked):
    """Everything the "Check before importing" page shows."""
    rows = {VALID: [], DUPLICATE: [], CONFLICT: [], REJECTED: []}
    for result in checked.results:
        rows[result.result].append(preview_row(result))

    return {
        "file_name": checked.file_name,
        "total_rows": len(checked.results),
        "empty_lines": checked.csv_file.empty_lines,
        "extra_columns": checked.csv_file.extra_columns,
        "counts": checked.counts,
        "valid_rows": rows[VALID],
        "warnings": [row for row in rows[VALID] if row["message"]],
        "duplicates": rows[DUPLICATE],
        "conflicts": rows[CONFLICT],
        "rejected": rows[REJECTED],
    }


def preview_row(result):
    details = result.details
    if details is None:
        # A rejected row has no clean values, so we show the original text.
        values = result.row.values
        return {
            "row_number": result.row.number,
            "invoice_no": clean_text(values.get("invoice_no", "")),
            "customer_name": clean_text(values.get("customer_name", "")),
            "message": result.message,
        }
    return {
        "row_number": result.row.number,
        "invoice_no": details.invoice_no,
        "customer_name": details.customer_name,
        "invoice_date": details.invoice_date.isoformat(),
        "amount": f"{details.amount:.2f}",  # text, so no digit can get lost on the way
        "message": result.message,
    }


def import_as_json(run):
    """One import, for the result page and for the History page."""
    return {
        "id": run.id,
        "file_name": run.file_name,
        "created_at": format_time(run.created_at),
        "total_rows": run.total_rows,
        "imported": run.imported,
        "skipped": run.skipped,
        "conflicts": run.conflicts,
        "rejected": run.rejected,
    }


def invoice_as_json(invoice):
    return {
        "id": invoice.id,
        "invoice_no": invoice.invoice_no,
        "customer_name": invoice.customer_name,
        "phone": format_phone(invoice.phone),
        "invoice_date": invoice.invoice_date.isoformat(),
        "amount": str(signed_amount(invoice)),  # with a minus for refunds, so the rows visibly add up
        "payment_method": invoice.payment_method,
        "status": invoice.status,
    }


def review_as_json(invoice):
    return {
        "id": invoice.id,
        "invoice_no": invoice.invoice_no,
        "customer_name": invoice.customer_name,
        "phone_is_missing": phone_is_missing(invoice),
        "amount_is_zero": amount_is_zero(invoice),
    }


def conflict_as_json(conflict):
    """Both versions, field by field."""
    invoice = conflict.invoice
    old = invoice.details
    if conflict.old_details:
        # Already decided. The invoice may have changed since then, so we show what was saved that day.
        old = InvoiceDetails.from_json(conflict.old_details)
    new = InvoiceDetails.from_json(conflict.new_details)
    different = different_fields(old, new)
    return {
        "id": conflict.id,
        "invoice_no": invoice.invoice_no,
        "customer_name": old.customer_name,
        "old_source": describe_source(invoice.source_row, conflict.source_row),
        "new_source": describe_source(conflict.source_row, invoice.source_row),
        "fields": [
            {
                "name": name,
                "label": label,
                "old": show_field(old, name),
                "new": show_field(new, name),
                "is_different": name in different,
            }
            for name, label in FIELD_LABELS.items()
        ],
        "decision": conflict.get_decision_display(),
        "decided_by": conflict.decided_by.username if conflict.decided_by else "",
        "decided_at": format_time(conflict.decided_at) if conflict.decided_at else "",
    }


def describe_source(row, other):
    """For example "row 3". If the two rows are from different files, we add the file name."""
    if row.import_run_id == other.import_run_id:
        return f"row {row.row_number}"
    return f"row {row.row_number} of {row.import_run.file_name}"


def change_as_json(change):
    return {
        "id": change.id,
        "changed_at": format_time(change.changed_at),
        "invoice_no": change.invoice.invoice_no,
        "field": change.field,
        "old_value": change.old_value,
        "new_value": change.new_value,
        "changed_by": change.changed_by.username,
        "note": change.note,
    }


def dashboard_as_json(totals):
    """The same totals, with every amount as text, so no digit can get lost on the way."""

    def as_text(total):
        return {**total, "amount": str(total["amount"])}

    return {
        name: [as_text(row) for row in value] if isinstance(value, list) else as_text(value)
        for name, value in totals.items()
    }

"""Turns our Python objects into the JSON that React receives."""
from .classify import CONFLICT, DUPLICATE, REJECTED, VALID
from .cleaning import clean_text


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

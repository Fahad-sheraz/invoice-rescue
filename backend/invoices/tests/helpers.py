"""Small helpers that build CSV files for the tests."""
import csv
import io

from django.core.files.uploadedfile import SimpleUploadedFile

COLUMNS = "invoice_no customer_name phone email invoice_date amount payment_method status".split()

# A correct invoice. Each test changes only the part it is about.
GOOD_ROW = {
    "invoice_no": "INV-1",
    "customer_name": "Ali Khan",
    "phone": "0300-1234567",
    "email": "ali@example.com",
    "invoice_date": "01/12/2026",
    "amount": "500",
    "payment_method": "Cash",
    "status": "paid",
}


def make_csv(*rows, columns=COLUMNS):
    """Build a CSV file. Each row is a dictionary with only the values that are different."""
    text = io.StringIO()
    writer = csv.writer(text)
    writer.writerow(columns)
    for changes in rows:
        values = {**GOOD_ROW, **changes}
        writer.writerow([values[name] for name in columns])
    return text.getvalue().encode()


def import_file(api, data, name="client-invoices.csv"):
    """Do what the admin does: look at the preview, then click Import. Return the saved import."""
    preview = api.post("/api/imports/preview/", {"file": SimpleUploadedFile(name, data)}).json()
    answer = api.post("/api/imports/", {"file": SimpleUploadedFile(name, data), **preview["counts"]})
    assert answer.status_code == 201, answer.content
    return answer.json()


def counts(saved_import):
    return [saved_import[name] for name in ("imported", "skipped", "conflicts", "rejected")]


def read_download(answer):
    """Open a CSV download and return its rows."""
    return list(csv.reader(io.StringIO(answer.content.decode("utf-8-sig"), newline="")))

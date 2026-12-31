"""The two CSV downloads."""
import pytest

from invoices.services.exports import safe_text
from invoices.models import Invoice

from .helpers import COLUMNS, counts, import_file, make_csv, read_download


def test_clean_export(api, sample):
    import_file(api, sample)
    header, *rows = read_download(api.get("/api/invoices/export/"))
    assert header == COLUMNS
    assert len(rows) == 13
    assert rows[0] == [
        "INV-1001", "Ali Khan", "+92 300 1234567", "ali@example.com", "2026-12-01", "1250.50", "Cash", "paid",
    ]  # fmt: skip


def test_the_export_follows_the_filter(api, sample):
    import_file(api, sample)
    _, *rows = read_download(api.get("/api/invoices/export/?status=refunded&method=EasyPaisa"))
    assert [row[0] for row in rows] == ["INV-1017"]


def test_importing_our_own_export_changes_nothing(api, sample):
    import_file(api, sample)
    export = api.get("/api/invoices/export/").content
    assert counts(import_file(api, export, name="clean-invoices.csv")) == [0, 13, 0, 0]


def test_importing_our_own_export_works_with_difficult_text_too(api):
    import_file(
        api,
        make_csv(
            {"invoice_no": "=1+1", "customer_name": '=HYPERLINK("x")', "payment_method": "@home"},
            {"invoice_no": "B", "customer_name": 'Ali "Bhai", Khan', "email": "+ali@example.com"},
            {"invoice_no": "C", "customer_name": "- Zoë", "phone": "", "email": "", "amount": "0"},
            {"invoice_no": "D", "amount": "(500)", "status": "refunded"},
        ),
    )
    assert Invoice.objects.count() == 4
    export = api.get("/api/invoices/export/")
    assert ["'=1+1", '\'=HYPERLINK("x")'] in [row[:2] for row in read_download(export)]
    assert counts(import_file(api, export.content)) == [0, 4, 0, 0]


def test_error_report_has_the_original_text_and_the_reason(api, sample):
    saved = import_file(api, sample)
    header, *rows = read_download(api.get(f"/api/imports/{saved['id']}/errors/"))
    assert header == ["row_number", *COLUMNS, "reason"]
    assert [(row[0], row[-1]) for row in rows] == [
        ("6", "Invalid email"),
        ("9", "Date does not exist (31/02/2026)"),
        ("13", "Phone number too short"),
        ("14", "Amount contains the letter O"),
        ("19", "Missing invoice number"),
    ]
    assert rows[3][1:9] == [
        "INV-1011", "Omar Farooq", "0311-4445556", "omar@example.com", "07/12/2026", "1,00O", "Cash", "paid",
    ]  # fmt: skip


def test_error_report_keeps_rows_with_too_many_or_too_few_columns(api):
    data = make_csv() + b"INV-1,short\r\nINV-2,a,b,c,d,e,f,g,h,too long\r\n"
    saved = import_file(api, data)
    header, short, long = read_download(api.get(f"/api/imports/{saved['id']}/errors/"))
    assert len(header) == len(short) == len(long) == 12
    assert short[1:3] == ["INV-1", "short"]
    assert long[1:11] == ["INV-2", "a", "b", "c", "d", "e", "f", "g", "h", "too long"]
    assert short[-1] == "Wrong number of columns (2 instead of 8)"


@pytest.mark.parametrize("value", ["=1+1", "+SUM(A1)", "-1+cmd", "@SUM(A1)", " =1+1", "-"])
def test_text_that_excel_could_run_gets_a_quote(value):
    assert safe_text(value) == "'" + value


@pytest.mark.parametrize("value", ["", "Ali", "+92 300 1234567", "-500", "-Rs 500", "1250.50", "a=b"])
def test_normal_values_stay_the_same(value):
    assert safe_text(value) == value

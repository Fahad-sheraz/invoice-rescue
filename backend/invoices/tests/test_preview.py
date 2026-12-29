"""The preview API. It checks a file and saves nothing."""
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient


def send_preview(api, data, name="client-invoices.csv"):
    return api.post("/api/imports/preview/", {"file": SimpleUploadedFile(name, data)})


def test_preview_of_the_client_file(api, sample):
    preview = send_preview(api, sample).json()

    assert preview["file_name"] == "client-invoices.csv"
    assert preview["total_rows"] == 20
    assert preview["counts"] == {"valid": 13, "duplicate": 1, "conflict": 1, "rejected": 5}
    assert len(preview["valid_rows"]) == 13
    assert [row["row_number"] for row in preview["warnings"]] == [8, 12, 16]
    assert [row["row_number"] for row in preview["rejected"]] == [6, 9, 13, 14, 19]
    assert preview["valid_rows"][0] == {
        "row_number": 2,
        "invoice_no": "INV-1001",
        "customer_name": "Ali Khan",
        "invoice_date": "2026-12-01",
        "amount": "1250.50",
        "message": "",
    }


def test_a_bad_file_gives_a_clear_message_and_no_preview(api):
    answer = send_preview(api, b"\x89PNG\x00", name="photo.png")
    assert answer.status_code == 400
    assert answer.json() == {"error": "This file is not a CSV."}

    answer = send_preview(api, b"invoice_no,amount\nINV-1,5\n")
    assert "customer_name, phone, email" in answer.json()["error"]


def test_no_file(api):
    answer = api.post("/api/imports/preview/", {})
    assert answer.json() == {"error": "Please choose a CSV file."}


def test_preview_needs_a_login(db, sample):
    assert send_preview(APIClient(), sample).status_code == 401

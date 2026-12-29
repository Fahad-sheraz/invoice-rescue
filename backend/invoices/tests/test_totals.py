"""All money. The numbers for the client's file come from section 11 of PROMPT.md."""
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode

import pytest

from .helpers import import_file, make_csv, read_download

SEVERAL_MONTHS = Path(__file__).parent / "files" / "several-months.csv"


def get_list(api, **filters):
    answer = api.get("/api/invoices/?" + urlencode(filters))
    assert answer.status_code == 200, answer.content
    return answer.json()


def sum_of_rows(invoice_list):
    return sum(Decimal(row["amount"]) for row in invoice_list["rows"])


def test_dashboard_after_the_first_import(api, sample):
    import_file(api, sample)
    totals = api.get("/api/dashboard/").json()

    def total(name):
        return totals[name]["amount"], totals[name]["count"]

    assert total("paid") == ("20650.50", 9)
    assert total("refunded") == ("1600.00", 2)
    assert total("net") == ("19050.50", 11)
    assert total("pending") == ("750.25", 1)
    assert total("cancelled") == ("2600.00", 1)
    assert [(row["method"], row["amount"]) for row in totals["by_method"]] == [
        ("Cash", "5750.50"),
        ("Card", "5300.00"),
        ("Bank Transfer", "8200.00"),
        ("JazzCash", "900.00"),
        ("EasyPaisa", "-1100.00"),
    ]
    assert totals["by_month"] == [
        {"month": "2026-12", "name": "December 2026", "count": 11, "amount": "19050.50"}
    ]


def test_empty_dashboard(api):
    totals = api.get("/api/dashboard/").json()
    assert totals["net"] == {"count": 0, "amount": "0.00"}
    assert totals["by_method"] == totals["by_month"] == []


def test_several_months_and_years(api):
    import_file(api, SEVERAL_MONTHS.read_bytes())
    totals = api.get("/api/dashboard/").json()
    assert [(row["name"], row["amount"]) for row in totals["by_month"]] == [
        ("November 2026", "10.00"),
        ("February 2026", "-600.00"),
        ("January 2026", "500.00"),  # the pending invoice is not in here
        ("December 2025", "125000.00"),
        ("November 2025", "749.75"),  # not mixed with November 2026
    ]
    cheque = totals["by_method"][-1]
    assert (cheque["method"].lower(), cheque["amount"], cheque["count"]) == ("cheque", "500.00", 2)


@pytest.mark.parametrize("file_name", ["sample", "several months"])
def test_every_dashboard_total_equals_the_invoices_behind_its_link(api, sample, file_name):
    import_file(api, sample if file_name == "sample" else SEVERAL_MONTHS.read_bytes())
    totals = api.get("/api/dashboard/").json()

    links = [(totals[name], {"status": name}) for name in ("net", "paid", "refunded", "pending", "cancelled")]
    links += [(row, {"status": "net", "method": row["method"]}) for row in totals["by_method"]]
    links += [(row, {"status": "net", "month": row["month"]}) for row in totals["by_month"]]
    assert len(links) >= 11

    for total, filters in links:
        invoice_list = get_list(api, **filters)
        expected = Decimal(total["amount"])
        if filters["status"] == "refunded":
            expected = -expected  # the rows of a refund have a minus
        assert sum_of_rows(invoice_list) == expected, filters
        assert invoice_list["count"] == len(invoice_list["rows"]) == total["count"], filters

    # The methods together, and the months together, are the net total again.
    for parts in (totals["by_method"], totals["by_month"]):
        assert sum(Decimal(row["amount"]) for row in parts) == Decimal(totals["net"]["amount"])


@pytest.mark.parametrize(
    "filters, summary",
    [
        ({"status": "net"}, "Net collected: 11 invoices, Rs 19,050.50"),
        ({"status": "paid"}, "Paid: 9 invoices, Rs 20,650.50"),
        ({"status": "pending"}, "Pending: 1 invoice, Rs 750.25"),
        (
            {"status": "refunded"},
            "Refunded: 2 invoices, Rs 1,600.00 paid back (so the rows have a minus)",
        ),
        ({"status": "net", "method": "EasyPaisa"}, "Net collected, EasyPaisa: 1 invoice, -Rs 1,100.00"),
        (
            {},
            "All invoices: 13 invoices, net collected Rs 19,050.50 (pending and cancelled are not counted)",
        ),
        (
            {"status": "paid", "method": "Cash", "month": "2026-12", "search": "ali"},
            "Paid, Cash, December 2026, ali: 2 invoices, Rs 2,250.50",
        ),
    ],
)
def test_the_line_above_the_list(api, sample, filters, summary):
    import_file(api, sample)
    assert get_list(api, **filters)["summary"] == summary


@pytest.mark.parametrize(
    "search, expected",
    [
        ("inv-1001", ["INV-1001"]),
        ("SARA", ["INV-1002"]),
        ("0300-1234567", ["INV-1001", "INV-1009"]),
        ("+92 300 1234567", ["INV-1001", "INV-1009"]),
        ("00923001234567", ["INV-1001", "INV-1009"]),
        ("3001234567", ["INV-1001", "INV-1009"]),
        ("0321", ["INV-1002", "INV-1014"]),
        ("98765", ["INV-1002"]),
        ("nobody", []),
        ("100%", []),
        ("a\x00b", []),
    ],
)
def test_search(api, sample, search, expected):
    import_file(api, sample)
    assert [row["invoice_no"] for row in get_list(api, search=search)["rows"]] == expected


def test_a_wrong_filter_is_an_error_and_is_never_ignored(api):
    for query in ("status=done", "month=2026-13", "month=december"):
        assert api.get(f"/api/invoices/?{query}").status_code == 400
        assert api.get(f"/api/invoices/export/?{query}").status_code == 400


def test_pages_of_50_rows(api):
    import_file(api, make_csv(*({"invoice_no": f"INV-{number:03}"} for number in range(120))))
    pages = [get_list(api, page=number) for number in (1, 2, 3)]
    assert [len(page["rows"]) for page in pages] == [50, 50, 20]
    assert len({row["invoice_no"] for page in pages for row in page["rows"]}) == 120
    assert all(page["summary"].startswith("All invoices: 120 invoices") for page in pages)
    # The export has all pages, plus one line with the column names.
    assert len(read_download(api.get("/api/invoices/export/"))) == 121

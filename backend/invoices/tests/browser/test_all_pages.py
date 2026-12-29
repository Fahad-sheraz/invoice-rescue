"""The whole app in a real browser, with the client's file. The numbers come from section 11 of PROMPT.md."""
import csv
import re
from decimal import Decimal

import pytest
from playwright.sync_api import expect

from invoices.tests.helpers import import_file, make_csv

IMPORT = "Import 13 valid rows"
IMPORT_AGAIN = "Finish import (0 new records)"


@pytest.fixture
def app(screen, admin, password):
    """Logged in, and the client's file is imported once."""
    screen.log_in(admin, password)
    screen.import_file(IMPORT)
    return screen


def read_money(text):
    """-Rs 1,100.00 becomes Decimal("-1100.00")"""
    return Decimal(text.replace("Rs ", "").replace(",", ""))


def amounts_in_list(page):
    column = page.locator("tbody tr td:nth-child(5)")
    return [read_money(text) for text in column.all_inner_texts()]


def test_import_and_import_again(app):
    page = app.page
    expect(page.get_by_text("20 of 20 rows accounted for.")).to_be_visible()
    assert app.counts("Import result counts") == [13, 1, 1, 5]
    expect(page.get_by_role("link", name="Resolve conflict")).to_be_visible()
    expect(page.get_by_role("link", name="Review 2 invoices")).to_be_visible()
    app.save("import-result")

    app.open("/import")
    app.choose_file()
    expect(page.get_by_role("button", name=IMPORT_AGAIN)).to_be_visible()
    assert app.counts("Import summary counts") == [0, 14, 1, 5]
    app.save("import-again-preview")
    page.get_by_role("button", name=IMPORT_AGAIN).click()
    expect(page.get_by_role("heading", name="Import complete")).to_be_visible()
    assert app.counts("Import result counts") == [0, 14, 1, 5]
    app.save("import-again-result")

    assert app.sidebar_number("Conflicts") == 1  # no second conflict
    app.go_to("History")
    rows = page.locator("tbody tr")
    expect(rows).to_have_count(2)
    app.save("history-imports")


def test_dashboard_numbers_and_links(app):
    page = app.page
    app.go_to("Dashboard")
    for text in (
        "Rs 19,050.50",
        "Rs 20,650.50",
        "Rs 1,600.00",
        "Rs 750.25",
        "Rs 5,750.50",
        "Rs 5,300.00",
        "Rs 8,200.00",
        "Rs 900.00",
        "-Rs 1,100.00",
    ):
        expect(page.get_by_text(text, exact=True).first).to_be_visible()
    app.save("dashboard")

    expected = {
        "Net collected": ("19050.50", 11),
        "Total paid": ("20650.50", 9),
        "Refunds": ("-1600.00", 2),  # in the list, refunds have a minus
        "Pending": ("750.25", 1),
        "Cash": ("5750.50", 5),
        "Card": ("5300.00", 2),
        "Bank Transfer": ("8200.00", 2),
        "JazzCash": ("900.00", 1),
        "EasyPaisa": ("-1100.00", 1),
        "December 2026": ("19050.50", 11),
    }
    links = page.get_by_role("link", name=re.compile("^View invoices: "))
    expect(links).to_have_count(len(expected))  # no link without a check
    for name, (amount, count) in expected.items():
        page.get_by_role("link", name=f"View invoices: {name}", exact=True).click()
        expect(page.locator("tbody tr")).to_have_count(count)
        assert sum(amounts_in_list(page)) == Decimal(amount), name
        summary = page.get_by_role("status").filter(has_text="invoice").inner_text()
        assert f"{count} invoice" in summary
        assert f"Rs {abs(Decimal(amount)):,.2f}" in summary
        page.go_back()
        expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()

    page.get_by_role("link", name="Cancelled Rs 2,600.00 is not counted.").click()
    expect(page.locator("tbody tr")).to_have_count(1)
    assert amounts_in_list(page) == [Decimal("2600.00")]


def test_invoice_filters_search_and_export(app):
    page = app.page
    app.go_to("Invoices")
    rows = page.locator("tbody tr")
    expect(rows).to_have_count(13)
    app.save("invoices")

    page.get_by_label("Filter by Status").select_option("paid")
    expect(page.get_by_text("Paid: 9 invoices, Rs 20,650.50")).to_be_visible()
    app.save("invoices-paid")
    page.get_by_label("Filter by Payment method").select_option("Cash")
    page.get_by_label("Filter by Month").select_option("2026-12")
    expect(rows).to_have_count(4)

    page.get_by_role("button", name="Clear").click()
    expect(rows).to_have_count(13)
    search = page.get_by_label("Search invoice, customer or phone")
    search.press_sequentially("0300-1234567")
    expect(rows).to_have_count(2)
    expect(search).to_have_value("0300-1234567")

    with page.expect_download() as download:
        page.get_by_role("button", name="Export clean CSV").click()
    assert download.value.suggested_filename == "clean-invoices.csv"
    with open(download.value.path(), encoding="utf-8-sig", newline="") as file:
        exported = list(csv.reader(file))
    assert [row[0] for row in exported] == ["invoice_no", "INV-1001", "INV-1009"]

    search.fill("nobody")
    expect(page.get_by_text("No invoices found.")).to_be_visible()


@pytest.mark.parametrize(
    "button, decision, net", [("Keep old", "Kept old", "Rs 19,050.50"), ("Use new", "Used new", "Rs 19,550.50")]
)
def test_conflicts(app, button, decision, net):
    page = app.page
    app.go_to("Conflicts")
    card = page.get_by_label("Conflict INV-1002")
    expect(card.locator("mark")).to_have_text(["Rs 2,000.00", "Rs 2,500.00"])
    # Both buttons must have the same style.
    keep, use = (card.get_by_role("button", name=name) for name in ("Keep old", "Use new"))
    assert keep.get_attribute("class") == use.get_attribute("class")
    app.save("conflicts-open")

    card.get_by_role("button", name=button).click()
    expect(page.get_by_text("There are no open conflicts.")).to_be_visible()
    assert app.sidebar_number("Conflicts") == 0
    page.get_by_role("tab", name="Resolved (1)").click()
    expect(page.locator("tbody tr")).to_contain_text(["INV-1002"])
    expect(page.get_by_role("cell", name=decision)).to_be_visible()
    app.save(f"conflicts-resolved-{decision.lower().replace(' ', '-')}")

    app.go_to("Dashboard")
    expect(page.get_by_text(net, exact=True).first).to_be_visible()
    app.go_to("History")
    page.get_by_role("tab", name="Changes").click()
    expect(page.locator("tbody tr")).to_have_count(1)


def test_needs_review(app):
    page = app.page
    app.go_to("Needs Review")
    panel = page.get_by_label("Fix invoice INV-1005")
    app.save("needs-review-phone")

    panel.get_by_label("Phone").fill("0300-123")
    panel.get_by_role("button", name="Save fix").click()
    expect(panel.get_by_role("alert")).to_have_text("Phone number too short")
    app.save("needs-review-wrong-phone")
    assert app.sidebar_number("Needs Review") == 2  # nothing was saved

    panel.get_by_label("Phone").fill("0307-1231234")
    panel.get_by_label("Note").fill("Asked by phone")
    panel.get_by_role("button", name="Save fix").click()

    panel = page.get_by_label("Fix invoice INV-1013")
    expect(panel).to_be_visible()
    app.save("needs-review-amount")
    panel.get_by_label("Amount is really 0").check()
    expect(panel.get_by_label("Amount", exact=True)).to_be_disabled()
    panel.get_by_label("Amount is really 0").uncheck()
    panel.get_by_label("Amount", exact=True).fill("Rs 1,000")
    panel.get_by_role("button", name="Save fix").click()
    expect(page.get_by_text("Nothing needs a review.")).to_be_visible()
    assert app.sidebar_number("Needs Review") == 0
    app.save("needs-review-empty")

    app.go_to("Dashboard")
    expect(page.get_by_text("Rs 21,650.50", exact=True)).to_be_visible()
    app.go_to("History")
    page.get_by_role("tab", name="Changes").click()
    expect(page.locator("tbody tr")).to_have_count(2)
    expect(page.get_by_role("cell", name="Asked by phone")).to_be_visible()
    app.save("history-changes")

    app.import_file(IMPORT_AGAIN)
    assert app.counts("Import result counts") == [0, 14, 1, 5]


def test_error_report_from_the_result_page_and_from_history(app):
    page = app.page
    with page.expect_download() as download:
        page.get_by_role("button", name="Download error report").click()
    with open(download.value.path(), encoding="utf-8-sig", newline="") as file:
        from_result_page = file.read()
    assert from_result_page.count("\n") == 6  # the column names and 5 rows
    app.go_to("History")
    with page.expect_download() as download:
        page.get_by_role("button", name="Download").click()
    with open(download.value.path(), encoding="utf-8-sig", newline="") as file:
        assert file.read() == from_result_page


def test_if_someone_else_imported_first_the_admin_sees_new_numbers(app, api, sample):
    # Open a preview while the conflict is open. Then the conflict is decided in "another tab".
    page = app.page
    app.open("/import")
    app.choose_file()
    expect(page.get_by_role("button", name=IMPORT_AGAIN)).to_be_visible()
    conflict = api.get("/api/conflicts/").json()["rows"][0]
    api.post(f"/api/conflicts/{conflict['id']}/decision/", {"decision": "keep_old"})

    page.get_by_role("button", name=IMPORT_AGAIN).click()
    expect(page.get_by_role("alert")).to_contain_text("Nothing was saved")
    assert app.counts("Import summary counts") == [0, 15, 0, 5]


def test_empty_pages_tell_what_to_do(screen, admin, password):
    screen.log_in(admin, password)
    expect(screen.page.get_by_text("There are no invoices yet.")).to_be_visible()
    screen.save("dashboard-empty")
    for name, text in (
        ("Conflicts", "There are no open conflicts."),
        ("Needs Review", "Nothing needs a review."),
        ("Invoices", "No invoices found."),
        ("History", "There are no imports yet."),
    ):
        screen.go_to(name)
        expect(screen.page.get_by_text(text)).to_be_visible()


def test_when_the_login_is_over_the_login_page_opens(app):
    app.page.context.clear_cookies()
    app.page.get_by_label("Main navigation").get_by_role("link", name="Invoices").click()
    expect(app.page.get_by_label("Username")).to_be_visible()


def test_when_the_server_is_gone_there_is_a_message_and_a_retry(app):
    page = app.page
    page.route("**/api/dashboard/", lambda route: route.abort())
    app.go_to("Dashboard")
    expect(page.get_by_text("Cannot reach the server. Please try again.")).to_be_visible()
    page.unroute("**/api/dashboard/")
    page.get_by_role("button", name="Try again").click()
    expect(page.get_by_text("Net by month")).to_be_visible()


def test_a_double_click_imports_only_once(screen, admin, password, api):
    screen.log_in(admin, password)
    screen.open("/import")
    screen.choose_file()
    screen.page.get_by_role("button", name=IMPORT).dblclick()
    expect(screen.page.get_by_role("heading", name="Import complete")).to_be_visible()
    assert len(api.get("/api/imports/").json()["rows"]) == 1


def test_drag_and_drop(screen, admin, password, sample):
    screen.log_in(admin, password)
    screen.open("/import")
    dropped = screen.page.evaluate_handle(
        """text => {
            const data = new DataTransfer();
            data.items.add(new File([text], "dropped.csv"));
            return data;
        }""",
        sample.decode(),
    )
    screen.page.get_by_label("Upload CSV file").dispatch_event("drop", {"dataTransfer": dropped})
    expect(screen.page.get_by_text("dropped.csv")).to_be_visible()
    assert screen.counts("Import summary counts") == [13, 1, 1, 5]


def test_the_amount_is_really_zero(app):
    app.go_to("Needs Review")
    app.page.get_by_role("button", name="Fix INV-1013").click()
    panel = app.page.get_by_label("Fix invoice INV-1013")
    panel.get_by_label("Amount is really 0").check()
    panel.get_by_role("button", name="Save fix").click()
    expect(app.page.get_by_text("INV-1013 is saved.")).to_be_visible()
    assert app.sidebar_number("Needs Review") == 1


def test_page_numbers(screen, admin, password, api):
    import_file(api, make_csv(*({"invoice_no": f"INV-{number:03}"} for number in range(120))))
    screen.log_in(admin, password)
    screen.go_to("Invoices")
    rows = screen.page.locator("tbody tr")
    expect(rows).to_have_count(50)
    screen.page.get_by_role("button", name="Page 3").click()
    expect(rows).to_have_count(20)
    screen.page.get_by_label("Filter by Status").select_option("paid")
    expect(rows).to_have_count(50)  # another filter starts at page 1 again

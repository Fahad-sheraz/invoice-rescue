"""Page addresses: "/", /login, the way back after a login, unknown pages, Refresh, Back and Forward."""
import re
from urllib.parse import quote

import pytest
from playwright.sync_api import expect

from invoices.tests.helpers import import_file, make_csv

# address -> the title on that page
PAGES = {
    "/dashboard": "Dashboard",
    "/import": "Import invoices",
    "/import/result/{import_id}": "Import complete",
    "/conflicts?tab=resolved": "Conflicts",
    "/needs-review": "Needs Review",
    "/invoices?status=paid&method=Cash": "Invoices",
    "/history?tab=changes": "History",
}


@pytest.fixture
def inside(screen, admin, password):
    """Logged in."""
    screen.log_in(admin, password)
    return screen


def expect_address(screen, address):
    expect(screen.page).to_have_url(screen.url + address)


def expect_title(screen, title):
    expect(screen.page.get_by_role("heading", name=title, level=1)).to_be_visible()


def fill_login(screen, admin, password):
    screen.page.get_by_label("Username").fill(admin.username)
    screen.page.get_by_label("Password").fill(password)
    screen.page.keyboard.press("Enter")


# --- "/" and /login ---------------------------------------------------------


def test_start_address_without_login(screen, db):
    screen.open("/")
    expect_address(screen, "/login")
    expect(screen.page.get_by_label("Username")).to_be_visible()


@pytest.mark.parametrize("address", ["/", "/login"])
def test_start_address_and_login_page_with_login(inside, address):
    inside.open(address)
    expect_address(inside, "/dashboard")
    expect_title(inside, "Dashboard")


def test_the_login_is_found_even_if_the_browser_forgot_its_note(inside):
    inside.page.evaluate("localStorage.clear()")
    inside.open("/invoices?status=paid")
    expect_address(inside, "/invoices?status=paid")
    expect_title(inside, "Invoices")


def test_start_address_when_the_login_is_over(inside):
    inside.page.context.clear_cookies()
    inside.open("/")
    expect_address(inside, "/login")


def test_start_address_never_gets_stuck(inside):
    page = inside.page
    page.route("**/api/login/", lambda route: route.abort())
    inside.open("/")
    expect(page.get_by_role("alert")).to_contain_text("Cannot reach the server.")
    expect(page.get_by_label("Main navigation")).to_be_visible()
    page.unroute("**/api/login/")
    page.get_by_role("button", name="Try again").click()
    expect_address(inside, "/dashboard")


# --- The way back after a login ---------------------------------------------


def test_after_login_the_same_page_opens_with_its_filters(screen, admin, password, api, sample):
    import_file(api, sample)
    screen.open("/invoices?status=paid&method=Cash")
    expect_address(screen, "/login?next=" + quote("/invoices?status=paid&method=Cash", safe=""))
    fill_login(screen, admin, password)
    expect_address(screen, "/invoices?status=paid&method=Cash")
    expect(screen.page.get_by_label("Filter by Status")).to_have_value("paid")
    expect(screen.page.locator("tbody tr")).to_have_count(4)


@pytest.mark.parametrize(
    "bad",
    [
        "https://evil.example/",
        "//evil.example/",
        "/\\evil.example/",
        "/\t/evil.example/",
        "/.//evil.example/",
        "javascript:alert(1)",
        "http://[",
        "invoices",
        "",
        "/login",
    ],
)
def test_next_can_only_be_a_page_of_this_app(screen, admin, password, bad):
    screen.open("/login?next=" + quote(bad, safe=""))
    fill_login(screen, admin, password)
    expect_address(screen, "/dashboard")
    expect_title(screen, "Dashboard")


# --- The end of a login -----------------------------------------------------


def test_log_out_opens_the_login_page(inside):
    inside.go_to("History")
    inside.page.get_by_role("button", name="Log out").click()
    expect_address(inside, "/login")
    inside.page.go_back()  # the old page must not show data again
    expect(inside.page.get_by_label("Username")).to_be_visible()
    expect(inside.page.get_by_label("Main navigation")).to_have_count(0)


def test_log_out_works_when_the_login_is_already_over(inside):
    inside.page.context.clear_cookies()
    inside.page.get_by_role("button", name="Log out").click()
    expect_address(inside, "/login")
    expect(inside.page.get_by_role("alert")).to_have_count(0)


def test_log_out_without_an_answer_can_be_tried_again(inside):
    page = inside.page
    page.route("**/api/logout/", lambda route: route.abort())
    page.get_by_role("button", name="Log out").click()
    expect(page.get_by_role("alert")).to_contain_text("Cannot reach the server.")
    expect_title(inside, "Dashboard")  # the page is still there
    page.unroute("**/api/logout/")
    page.get_by_role("button", name="Try again").click()
    expect_address(inside, "/login")


def test_when_the_login_is_over_the_admin_comes_back_to_the_same_page(inside, admin, password):
    inside.page.context.clear_cookies()
    inside.page.get_by_label("Main navigation").get_by_role("link", name="Invoices").click()
    expect_address(inside, "/login?next=%2Finvoices")
    fill_login(inside, admin, password)
    expect_address(inside, "/invoices")


# --- Unknown addresses ------------------------------------------------------


@pytest.mark.parametrize("address", ["/nothing-here", "/invoices/5", "/import/result/999999", "/import/result/abc"])
def test_an_unknown_address_shows_page_not_found(inside, address):
    inside.open(address)
    expect_title(inside, "Page not found")
    expect_address(inside, address)  # so the admin can see the mistake in the address
    inside.page.get_by_role("link", name="Go to the dashboard").click()
    expect_address(inside, "/dashboard")


# --- Refresh, Back and Forward ----------------------------------------------


def test_refresh_back_and_forward_on_every_page(inside, api, sample):
    import_id = import_file(api, sample)["id"]
    pages = [(address.format(import_id=import_id), title) for address, title in PAGES.items()]

    for address, title in pages:
        inside.open(address)
        expect_title(inside, title)
        inside.page.reload()
        expect_title(inside, title)
        expect_address(inside, address)
    for address, title in reversed(pages[:-1]):
        inside.page.go_back()
        expect_title(inside, title)
        expect_address(inside, address)
    for address, title in pages[1:]:
        inside.page.go_forward()
        expect_title(inside, title)
        expect_address(inside, address)


def test_back_and_forward_inside_the_app(inside):
    names = ["Conflicts", "Needs Review", "Invoices", "History"]
    for name in names:
        inside.go_to(name)
    for name in ["Invoices", "Needs Review", "Conflicts", "Dashboard"]:
        inside.page.go_back()
        expect_title(inside, name)
    for name in names:
        inside.page.go_forward()
        expect_title(inside, name)


def test_page_numbers_stay_after_refresh_and_back(inside, api):
    import_file(api, make_csv(*({"invoice_no": f"INV-{number:03}", "phone": ""} for number in range(120))))
    page = inside.page
    rows = page.locator("tbody tr")
    inside.go_to("Needs Review")
    page.get_by_role("button", name="Page 3").click()
    expect(rows).to_have_count(20)
    expect_address(inside, "/needs-review?page=3")
    page.reload()
    expect(rows).to_have_count(20)
    page.go_back()
    expect_address(inside, "/needs-review")
    expect(rows).to_have_count(50)


# --- The import preview -----------------------------------------------------

CLOSED = "The preview is closed"


@pytest.fixture
def preview(inside):
    """Logged in, with the preview of the client's file open."""
    inside.go_to_import()
    inside.choose_file()
    expect_title(inside, "Check before importing")
    return inside


def test_refresh_on_the_preview_goes_to_import_with_a_message(preview):
    page = preview.page
    page.reload()
    expect_address(preview, "/import")
    expect(page.get_by_text(CLOSED)).to_be_visible()
    preview.save("import-preview-closed")

    preview.choose_file()  # the message is gone when it did its job, also after Back
    expect_title(preview, "Check before importing")
    page.go_back()
    expect_title(preview, "Import invoices")
    expect(page.get_by_text(CLOSED)).to_have_count(0)
    page.go_forward()
    expect_title(preview, "Check before importing")


def test_cancel_shows_no_message(preview):
    preview.page.get_by_role("button", name="Cancel").click()
    expect_address(preview, "/import")
    expect(preview.page.get_by_text(CLOSED)).to_have_count(0)
    preview.page.go_back()  # the file is forgotten, so there is no old preview
    expect(preview.page.get_by_text(CLOSED)).to_be_visible()


def test_after_an_import_back_does_not_open_the_old_preview(preview):
    preview.page.get_by_role("button", name="Import 13 valid rows").click()
    expect(preview.page).to_have_url(re.compile(r"/import/result/\d+$"))
    preview.page.go_back()
    expect_address(preview, "/import")
    expect_title(preview, "Import invoices")
    expect(preview.page.get_by_text(CLOSED)).to_have_count(0)

"""Login, Import and Import Preview in a real browser."""
import pytest
from playwright.sync_api import expect

from invoices.tests.helpers import make_csv


def test_login_page(screen, admin, password):
    page = screen.page
    screen.open("/")
    expect(page.get_by_label("Username")).to_have_value("")
    expect(page.get_by_role("alert")).to_have_count(0)

    page.get_by_label("Username").fill(admin.username)
    page.get_by_label("Password").fill("wrong")
    page.keyboard.press("Enter")  # the form works with the keyboard
    expect(page.get_by_role("alert")).to_have_text("errorWrong username or password.")
    screen.save("login-wrong-password")

    page.get_by_label("Password").fill(password)
    page.keyboard.press("Enter")
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()

    page.get_by_role("button", name="Log out").click()
    expect(page.get_by_label("Username")).to_be_visible()


def test_preview_of_the_client_file(screen, admin, password):
    page = screen.page
    screen.log_in(admin, password)
    screen.open("/import")
    expect(page.get_by_role("heading", name="Import invoices")).to_be_visible()
    screen.save("import")
    screen.choose_file()

    expect(page.get_by_text("Nothing has been saved yet.")).to_be_visible()
    assert screen.counts("Import summary counts") == [13, 1, 1, 5]
    for reason in (
        "Invalid email",
        "Date does not exist (31/02/2026)",
        "Phone number too short",
        "Amount contains the letter O",
        "Missing invoice number",
        "Phone is missing",
        "Same phone and email as Ali Khan",
        "Amount is 0",
        "Rs 2,500.00 but row 3 says Rs 2,000.00",
        "same as row 2",
    ):
        expect(page.get_by_text(reason, exact=True)).to_be_visible()
    screen.save("import-preview")

    page.get_by_role("button", name="Show 13 rows").click()
    expect(page.get_by_label("Valid rows").locator("tbody tr")).to_have_count(13)

    page.get_by_role("button", name="Cancel").click()
    expect(page.get_by_role("heading", name="Import invoices")).to_be_visible()


@pytest.mark.parametrize(
    "name, content, message",
    [
        ("photo.png", b"\x89PNG\r\n\x1a\n\x00\x00", "This file is not a CSV."),
        ("empty.csv", b"", "This file is empty."),
        ("no-phone.csv", make_csv({}).replace(b"phone", b"tel"), "This column is missing: phone."),
    ],
)
def test_a_bad_file_shows_a_message_and_no_preview(screen, admin, password, name, content, message):
    screen.log_in(admin, password)
    screen.open("/import")
    expect(screen.page.get_by_role("alert")).to_have_count(0)
    screen.choose_file({"name": name, "mimeType": "text/plain", "buffer": content})
    expect(screen.page.get_by_role("alert")).to_contain_text(message)
    if name == "photo.png":
        screen.save("import-bad-file")
    expect(screen.page.get_by_role("heading", name="Import invoices")).to_be_visible()


def test_preview_after_a_refresh_asks_for_the_file_again(screen, admin, password):
    screen.log_in(admin, password)
    screen.open("/import")
    screen.choose_file()
    expect(screen.page.get_by_role("heading", name="Check before importing")).to_be_visible()
    screen.page.reload()
    expect(screen.page.get_by_role("heading", name="Import invoices")).to_be_visible()

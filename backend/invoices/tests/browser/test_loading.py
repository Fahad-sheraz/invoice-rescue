"""What the admin sees while the server is slow, away or broken.

The tests use a false clock (page.clock), so nobody waits 10 real seconds.
"""
import pytest
from playwright.sync_api import expect

from invoices.tests.helpers import import_file

NO_ANSWER = "Cannot reach the server."
TOO_SLOW = "The server did not answer within 10 seconds."
GREY_BOXES = ".bg-outline-variant"

# address, its API, the title that must stay visible
PAGES = [
    ("/", "login/", "Dashboard"),
    ("/dashboard", "dashboard/", "Dashboard"),
    ("/import/result/{import_id}", "imports/{import_id}/", "Import complete"),
    ("/conflicts", "conflicts/?*", "Conflicts"),
    ("/conflicts?tab=resolved", "conflicts/?*", "Conflicts"),
    ("/needs-review", "needs-review/?*", "Needs Review"),
    ("/invoices", "invoices/?*", "Invoices"),
    ("/history", "imports/?*", "History"),
    ("/history?tab=changes", "changes/?*", "History"),
]


@pytest.fixture
def app(screen, admin, password, api, sample):
    """Logged in, with one import. The clock only moves when the test says so."""
    screen.import_id = import_file(api, sample)["id"]
    screen.log_in(admin, password)
    screen.page.clock.install()
    return screen


def never_answer(page, api_path):
    """The request stays open, like on a server that hangs. "?" has a special meaning here, so we compare ourselves."""
    start = f"/api/{api_path.rstrip('*')}"
    is_ours = lambda url: start in url  # noqa: E731
    page.route(is_ours, lambda route: None)
    return is_ours


def expect_frame(page, title):
    """The sidebar and the page title are always there, and never the plain word "Loading"."""
    expect(page.get_by_label("Main navigation")).to_be_visible()
    expect(page.get_by_role("heading", name=title, level=1)).to_be_visible()
    assert "Loading" not in page.locator("body").inner_text()


@pytest.mark.parametrize("address, api_path, title", PAGES)
def test_a_slow_page(app, address, api_path, title):
    page = app.page
    api_path = api_path.format(import_id=app.import_id)
    is_ours = never_answer(page, api_path)
    page.clock.pause_at(page.evaluate("Date.now()") + 1000)
    app.open(address.format(import_id=app.import_id))
    loading = page.get_by_role("status", name="Loading")

    expect_frame(page, title)
    page.clock.run_for(250)
    expect(loading).to_have_count(1)
    expect(loading.locator(GREY_BOXES)).to_have_count(0)  # too early

    page.clock.run_for(100)
    expect(loading.locator(GREY_BOXES).first).to_be_visible()
    expect_frame(page, title)
    app.save("loading" + address.format(import_id="").replace("/", "-").replace("?tab=", "-").rstrip("-"))

    page.clock.run_for(9000)
    expect(page.get_by_role("alert")).to_have_count(0)  # not 10 seconds yet
    page.clock.run_for(1000)
    expect(page.get_by_role("alert")).to_contain_text(TOO_SLOW)
    expect(loading).to_have_count(0)
    expect_frame(page, title)

    page.unroute(is_ours)
    page.get_by_role("button", name="Try again").click()
    expect(page.get_by_role("alert")).to_have_count(0)
    expect(loading).to_have_count(0)
    expect_frame(page, title)


def test_a_fast_page_shows_no_grey_boxes(app):
    page = app.page
    page.clock.pause_at(page.evaluate("Date.now()") + 1000)  # 300 ms never pass
    app.open("/dashboard")
    expect(page.get_by_text("Net by month")).to_be_visible()
    expect(page.get_by_role("status", name="Loading")).to_have_count(0)


def test_another_filter_shows_grey_boxes_and_not_the_old_rows(app):
    page = app.page
    app.go_to("Invoices")
    expect(page.locator("tbody tr")).to_have_count(13)
    never_answer(page, "invoices/?status=refunded")
    page.get_by_label("Filter by Status").select_option("refunded")
    page.clock.run_for(350)
    expect(page.get_by_role("status", name="Loading").locator(GREY_BOXES).first).to_be_visible()
    expect(page.get_by_text("INV-1001")).to_have_count(0)


@pytest.mark.parametrize("answer", ["away", "crashed", "not our data"])
def test_a_failed_request_can_be_tried_again(app, answer):
    page = app.page

    app.server_errors_are_expected = True

    def fail(route):
        if answer == "away":
            route.abort()
        elif answer == "crashed":
            route.fulfill(status=503, body="<h1>Server Error</h1>")
        else:
            route.fulfill(status=200, content_type="text/html", body="<h1>A page of ngrok</h1>")

    page.route("**/api/dashboard/", fail)
    app.open("/dashboard")
    expect(page.get_by_role("alert")).to_contain_text("Please try again.")
    expect_frame(page, "Dashboard")
    page.unroute("**/api/dashboard/")
    page.get_by_role("button", name="Try again").click()
    expect(page.get_by_text("Net by month")).to_be_visible()


def test_the_login_form_never_waits(screen, admin, password):
    page = screen.page
    page.clock.install()
    is_ours = never_answer(page, "login/")
    screen.open("/")
    page.get_by_label("Username").fill(admin.username)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_role("button", name="Logging in…")).to_be_visible()
    page.clock.run_for(10_100)
    expect(page.get_by_role("alert")).to_contain_text(TOO_SLOW)
    page.unroute(is_ours)
    page.get_by_role("button", name="Try again").click()
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()


def test_a_file_check_without_an_answer(app):
    page = app.page
    app.go_to_import()
    page.route("**/api/imports/preview/", lambda route: route.abort())
    app.choose_file()
    expect(page.get_by_role("alert")).to_contain_text(NO_ANSWER)
    page.unroute("**/api/imports/preview/")
    page.get_by_role("button", name="Try again").click()  # the same file, without choosing it again
    expect(page.get_by_role("heading", name="Check before importing")).to_be_visible()


def test_an_import_that_was_saved_but_the_answer_was_lost(screen, admin, password, api, sample):
    """The worst case: Django saved everything, but the browser never heard about it."""
    page = screen.page
    screen.log_in(admin, password)
    screen.go_to_import()
    screen.choose_file()
    save = page.get_by_role("button", name="Import 13 valid rows")
    expect(save).to_be_visible()

    def lose_the_answer(route):
        import_file(api, sample)  # Django saves the same import ...
        route.abort()  # ... but the browser gets no answer

    page.route("**/api/imports/", lose_the_answer)
    save.click()
    expect(page.get_by_role("alert")).to_contain_text(NO_ANSWER)
    expect(page.get_by_text("It is possible that this import is already saved.")).to_be_visible()

    page.unroute("**/api/imports/")
    page.get_by_role("button", name="Try again").click()
    expect(page.get_by_role("alert")).to_contain_text("Nothing was saved. Please check the new numbers.")
    assert screen.counts("Import summary counts") == [0, 14, 1, 5]
    assert api.get("/api/invoices/").json()["count"] == 13
    assert api.get("/api/imports/").json()["count"] == 1


def test_a_download_without_an_answer(app):
    page = app.page
    app.go_to("Invoices")
    page.route("**/api/invoices/export/*", lambda route: route.abort())
    page.get_by_role("button", name="Export clean CSV").click()
    expect(page.get_by_role("alert")).to_contain_text(NO_ANSWER)
    page.unroute("**/api/invoices/export/*")
    with page.expect_download():
        page.get_by_role("button", name="Try again").click()
    expect(page.get_by_role("alert")).to_have_count(0)


def test_an_old_download_error_goes_away_with_another_filter(app):
    """Otherwise "Try again" would download the list of the old filter."""
    page = app.page
    app.go_to("Invoices")
    page.route("**/api/invoices/export/*", lambda route: route.abort())
    page.get_by_role("button", name="Export clean CSV").click()
    expect(page.get_by_role("alert")).to_be_visible()
    page.get_by_label("Filter by Status").select_option("paid")
    expect(page.get_by_role("alert")).to_have_count(0)


def test_a_decision_and_a_fix_without_an_answer(app):
    page = app.page
    app.go_to("Conflicts")
    page.route("**/decision/", lambda route: route.abort())
    page.get_by_role("button", name="Keep old").click()
    expect(page.get_by_role("alert")).to_contain_text(NO_ANSWER)
    page.unroute("**/decision/")
    page.get_by_role("button", name="Try again").click()
    expect(page.get_by_text("The old version stays")).to_be_visible()

    app.go_to("Needs Review")
    panel = page.get_by_label("Fix invoice INV-1005")
    panel.get_by_label("Phone").fill("0307-1231234")
    page.route("**/fix/", lambda route: route.abort())
    panel.get_by_role("button", name="Save fix").click()
    expect(panel.get_by_role("alert")).to_contain_text(NO_ANSWER)
    page.unroute("**/fix/")
    panel.get_by_role("button", name="Try again").click()
    expect(page.get_by_text("INV-1005 is saved.")).to_be_visible()

"""Things that every browser test can use. A real browser (Chromium) opens the real pages."""
import re
from pathlib import Path

import pytest
from django.conf import settings
from playwright.sync_api import expect

from conftest import SAMPLE_FILE

SCREENSHOTS = Path(settings.PROJECT_DIR) / "docs" / "screenshots"


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    # The same size as the pictures in the design folder.
    return {**browser_context_args, "viewport": {"width": 1280, "height": 1024}}


@pytest.fixture
def screen(page, live_server, request):
    """The browser window, with small helpers so that the tests read like a story."""
    if not (settings.REACT_BUILD_DIR / "index.html").exists():
        pytest.fail("The React pages are not built. Run 'npm run build' in the frontend folder first.")

    problems = []
    page.on("console", lambda message: problems.append(message.text) if message.type == "error" else None)
    page.on("pageerror", lambda error: problems.append(str(error)))
    page.on("response", lambda answer: problems.append(f"{answer.status} {answer.url}") if answer.status >= 500 else None)
    screen = Screen(page, live_server.url, request.config.getoption("--save-screenshots"))
    yield screen
    if screen.server_errors_are_expected:
        return
    # The browser itself writes a line when an answer is 400, 401 or 409. Those are expected here.
    unexpected = [text for text in problems if "Failed to load resource" not in text]
    assert unexpected == [], "The browser console shows errors"


class Screen:
    def __init__(self, page, url, save_screenshots):
        self.page = page
        self.url = url
        self.save_screenshots = save_screenshots
        self.server_errors_are_expected = False  # a test can change this if it breaks the server on purpose

    def open(self, path):
        self.page.goto(self.url + path)

    def log_in(self, admin, password):
        self.open("/")
        self.page.get_by_label("Username").fill(admin.username)
        self.page.get_by_label("Password").fill(password)
        self.page.get_by_role("button", name="Log in").click()
        expect(self.page.get_by_role("button", name="Log out")).to_be_visible()

    def choose_file(self, file=SAMPLE_FILE):
        """file is a path, or a dictionary with name, mimeType and buffer."""
        self.page.get_by_label("CSV file", exact=True).set_input_files(file)

    def go_to(self, page_name):
        """Click a page in the sidebar."""
        self.page.get_by_label("Main navigation").get_by_role("link", name=page_name).click()
        expect(self.page.get_by_role("heading", name=page_name, level=1)).to_be_visible()

    def go_to_import(self):
        """The title of this page is not the same as its name in the sidebar."""
        self.page.get_by_label("Main navigation").get_by_role("link", name="Import").click()
        expect(self.page.get_by_role("heading", name="Import invoices")).to_be_visible()

    def import_file(self, button, file=SAMPLE_FILE):
        """Do the whole import: choose the file, look at the preview, click the button."""
        self.open("/import")
        self.choose_file(file)
        self.page.get_by_role("button", name=button).click()
        expect(self.page.get_by_role("heading", name="Import complete")).to_be_visible()

    def expect_sidebar_number(self, page_name, number):
        """Check the small number next to a page. It must be hidden when it is 0.

        The number is loaded again after every save, so we wait until it is right.
        """
        link = self.page.get_by_label("Main navigation").get_by_role("link", name=page_name)
        expect(link).to_have_text(re.compile(rf"{page_name}\s*{number or ''}$"))

    def counts(self, label):
        """Read the four big numbers on Import Preview or on the result page."""
        cards = self.page.get_by_label(label).get_by_role("article")
        expect(cards).to_have_count(4)
        return [int(cards.nth(i).locator(".text-headline-lg").inner_text()) for i in range(4)]

    def save(self, name):
        """Take a picture of the full page. Only when we ask for it with --save-screenshots."""
        if self.save_screenshots:
            self.page.evaluate("document.fonts.ready")
            self.page.mouse.move(0, 0)  # so no row is coloured by the mouse
            if not name.startswith("loading"):
                expect(self.page.get_by_role("status", name="Loading")).to_have_count(0)
            self.page.screenshot(path=SCREENSHOTS / f"{name}.png", full_page=True)
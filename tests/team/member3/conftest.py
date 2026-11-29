"""
Member 3 fixtures: browser (Playwright) tests for the stock-transfer module.

The dashboard loads jQuery and Bootstrap from CDNs. The test machine may have no
internet access, so those two requests are answered from copies kept in
tests/team/member3/vendor/ (same versions as the templates reference). Unlike the
upstream suite, the REAL Bootstrap CSS is served, so layout, contrast and
focus styles match what a user sees.

Shared fixtures (groups, manager, shop_user, make_item, app_config ...) come
from tests/conftest.py.
"""

import os
from pathlib import Path

import pytest
try:
    from playwright.sync_api import expect
except ImportError:  # CI jobs without Playwright (e.g. mutmut) skip the browser tests
    expect = None
    collect_ignore_glob = ["e2e/*"]

    def pytest_collection_modifyitems(config, items):
        skip = pytest.mark.skip(reason="Playwright is not installed")
        here = str(Path(__file__).parent)
        for item in items:
            if str(item.path).startswith(here) and "page" in item.fixturenames:
                item.add_marker(skip)

# Playwright's sync API runs an event loop in the test thread, which trips
# Django's async-context guard on ORM calls. The test code is synchronous.
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

VENDOR = Path(__file__).parent / "vendor"
PASSWORD = "test-pass-123"


@pytest.fixture
def page(page):
    page.route(
        "https://code.jquery.com/**",
        lambda r: r.fulfill(
            path=str(VENDOR / "jquery-3.7.1.min.js"),
            content_type="application/javascript",
        ),
    )
    page.route(
        "https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/**",
        lambda r: r.fulfill(
            path=str(VENDOR / "bootstrap-5.3.8.min.css"), content_type="text/css"
        ),
    )
    page.route(
        "https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/**",
        lambda r: r.fulfill(
            path=str(VENDOR / "bootstrap-5.3.0.min.css"), content_type="text/css"
        ),
    )
    return page


@pytest.fixture
def login(page, live_server):
    """Log in through the real login form and wait for the dashboard to load."""

    def _login(username, password=PASSWORD):
        page.goto(f"{live_server.url}/accounts/login/")
        page.fill('input[name="username"]', username)
        page.fill('input[name="password"]', password)
        page.click('button[type="submit"]')
        page.wait_for_url(f"{live_server.url}/")
        # The dashboard fills its tables by AJAX after load. (page.wait_for_function
        # cannot be used: the app's CSP forbids eval.)
        expect(page.locator("#userStatus")).to_contain_text("Hello")
        page.wait_for_load_state("networkidle")

    return _login


@pytest.fixture
def dialogs(page):
    """
    Collects the text of every alert() the app raises (the app reports all
    errors through alert()). Dialogs are accepted so the page keeps running.
    """
    messages = []

    def _on_dialog(dialog):
        messages.append(dialog.message)
        dialog.accept()

    page.on("dialog", _on_dialog)
    return messages


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    """
    Optional: route the browser through an intercepting proxy (OWASP ZAP) so the SAME
    Playwright tests drive ZAP's passive scanner. Set M3_PROXY=http://127.0.0.1:8090.
    '<-loopback>' makes Chromium send localhost traffic through the proxy too.
    """
    args = dict(browser_type_launch_args)
    proxy = os.environ.get("M3_PROXY")
    if proxy:
        args["proxy"] = {"server": proxy}
        args["args"] = list(args.get("args", [])) + ["--proxy-bypass-list=<-loopback>"]
    return args

"""
Regression tests for the accessibility fix to the login screen
(templates/registration/login.html). They FAIL on the baseline template and
PASS after the fix:
  * label 'Username' / 'Password' are programmatically tied to their inputs
  * a failed login shows an explanatory message in an alert region
  * the form sits inside a <main> landmark under a level-one heading
"""
import pytest
from playwright.sync_api import expect

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]


def test_labels_are_associated_with_inputs(page, live_server):
    page.goto(f"{live_server.url}/accounts/login/")
    expect(page.get_by_label("Username")).to_be_visible()
    expect(page.get_by_label("Password")).to_be_visible()


def test_failed_login_explains_what_to_correct(page, live_server, shop_user):
    page.goto(f"{live_server.url}/accounts/login/")
    page.get_by_label("Username").fill("shop1")
    page.get_by_label("Password").fill("wrong-password")
    page.get_by_role("button", name="Login").click()
    alert = page.get_by_role("alert")
    expect(alert).to_be_visible()
    expect(alert).to_contain_text("username or password")


def test_landmarks_and_heading(page, live_server):
    page.goto(f"{live_server.url}/accounts/login/")
    expect(page.get_by_role("main")).to_have_count(1)
    expect(page.get_by_role("heading", level=1, name="Login")).to_be_visible()

"""Small helpers shared by the Member 3 browser tests."""

from playwright.sync_api import Page


def request_units(page: Page, sku: str, qty: str) -> None:
    """Shop user types a quantity in the warehouse row's 'Transfer Qnt' field.

    The application reacts on blur, so the field is blurred after filling.
    """
    field = page.locator(f'#itemTable1 input.xferQntField[data-sku="{sku}"]')
    field.fill(qty)
    field.blur()


def pending_row(page: Page, sku: str):
    return page.locator(f'#itemTable3 tr[data-sku="{sku}"]')


def wait_for_dialog(page: Page, dialogs: list, count: int = 1, timeout_ms: int = 5000):
    """Wait until the app has raised `count` alert() dialogs; returns the list."""
    waited = 0
    while len(dialogs) < count and waited < timeout_ms:
        page.wait_for_timeout(50)
        waited += 50
    assert len(dialogs) >= count, (
        f"expected {count} alert dialog(s) within {timeout_ms} ms, got {dialogs}"
    )
    return dialogs


def assert_no_dialog(page: Page, dialogs: list, settle_ms: int = 600):
    """Give the page time to react, then assert it raised no alert()."""
    page.wait_for_timeout(settle_ms)
    assert dialogs == [], f"unexpected alert(s): {dialogs}"


def warehouse_qty_field(page: Page, sku: str):
    """Manager's editable warehouse-quantity input for a SKU."""
    return page.locator(
        f'#itemTable1 input[data-sku="{sku}"][data-field="quantity"]'
    )

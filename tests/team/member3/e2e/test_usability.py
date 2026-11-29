"""
Automated usability tests (brief section 3). No human participants.

UT-1  Workflow 1 (shop user requests a transfer): first a value the business
      rule rejects, check the error text tells the user what is wrong, then a
      corrected value succeeds.  Includes keyboard-only navigation: focus
      reaches the required field and the submit button in the expected order
      and the keyboard alone can submit the request.
UT-2  Workflow 2 (manager dispatches a pending transfer): open the task
      screen, complete the task, assert the confirmation the UI displays.

The app shows ALL errors through window.alert(); the tests read them through
Playwright's dialog event (see fixture `dialogs`).
"""

import pytest
from playwright.sync_api import expect

from stock_manager.models import Item, ShopItem, TransferItem

from .helpers import pending_row, request_units, wait_for_dialog, warehouse_qty_field

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]


def _focus_descriptor(page):
    """Identify the focused element: id, or role + data-sku for table inputs."""
    return page.evaluate(
        """() => {
            const e = document.activeElement;
            if (!e || e === document.body) return 'body';
            if (e.id) return '#' + e.id;
            if (e.dataset && e.dataset.sku) return e.tagName.toLowerCase() + '[data-sku=' + e.dataset.sku + ']';
            return e.tagName.toLowerCase() + '.' + e.className;
        }"""
    )


def test_ut1_shop_user_rejected_then_corrected_value_with_keyboard(
    page, login, shop_user, make_item, app_config, dialogs
):
    make_item(sku="SKU-1", description="Widget", quantity=5)
    make_item(sku="SKU-2", description="Gadget", quantity=8)
    login("shop1")

    # ---- Step 1: a value the business rule rejects (6 > 5 in stock) ----------
    request_units(page, "SKU-1", "6")
    wait_for_dialog(page, dialogs)
    error_text = dialogs[0]
    # The error must say WHAT is wrong (stock) ...
    assert "stock" in error_text.lower()
    # ... nothing was created
    expect(pending_row(page, "SKU-1")).to_have_count(0)
    assert TransferItem.objects.count() == 0
    # The app reloads the table after an error. Wait until the rejected value is cleared
    # from the field, otherwise the keyboard steps below race with that reload.
    expect(page.locator('#itemTable1 input.xferQntField[data-sku="SKU-1"]')).to_have_value("")
    page.wait_for_load_state("networkidle")
    # (UX-01, recorded in the usability report: the message does not say how
    #  many units ARE available, so the user must guess the corrected value.)

    # ---- Step 2: keyboard-only navigation to the corrected value ------------
    # Expected focus order = DOM order of the transfer fields (default sort is newest first).
    skus = page.eval_on_selector_all(
        "#itemTable1 input.xferQntField", "els => els.map(e => e.dataset.sku)"
    )
    assert sorted(skus) == ["SKU-1", "SKU-2"]
    page.locator("#searchBox1").focus()
    visited = [_focus_descriptor(page)]
    for _ in range(len(skus) + 1):  # -> refreshWarehouse -> each transfer field
        page.keyboard.press("Tab")
        visited.append(_focus_descriptor(page))
    expected = ["#searchBox1", "#refreshWarehouse"] + [f"input[data-sku={s}]" for s in skus]
    assert visited == expected, visited

    # Move focus (Shift+Tab / Tab) onto the SKU-1 required field.
    while _focus_descriptor(page) != "input[data-sku=SKU-1]":
        page.keyboard.press("Shift+Tab")

    # type the corrected value, leave the field with Tab (the app saves on blur)
    page.keyboard.type("5")
    page.keyboard.press("Tab")
    expect(pending_row(page, "SKU-1")).to_have_attribute("data-quantity", "5")

    # continue forward with Tab until the submit button; record order
    order = []
    for _ in range(30):
        page.keyboard.press("Tab")
        d = _focus_descriptor(page)
        order.append(d)
        if d == "#submitTransferRequest":
            break
    assert order[-1] == "#submitTransferRequest", f"submit button not reached: {order}"
    # required field(s) come BEFORE the submit button in the focus order
    assert "#searchBox3" in order and "#refreshTransfersPending" in order
    assert order.index("#refreshTransfersPending") < order.index("#submitTransferRequest")

    # the keyboard alone submits the request
    page.keyboard.press("Enter")
    expect(pending_row(page, "SKU-1")).to_have_attribute("data-ordered", "true")
    t = TransferItem.objects.get(shop_user=shop_user, item__sku="SKU-1")
    assert (t.quantity, t.ordered) == (5, True)
    assert dialogs == [error_text], "no further alerts expected after the correction"


def test_ut2_manager_dispatch_task_shows_confirmation(
    page, login, manager, shop_user, make_item, app_config, dialogs
):
    item = make_item(sku="SKU-1", description="Widget", quantity=10)
    TransferItem.objects.create(shop_user=shop_user, item=item, quantity=4, ordered=True)
    login("manager")

    # task screen: the pending panel lists the request, with the requester
    expect(page.locator("#transfersPendingSection h2")).to_have_text("Transfers Pending")
    expect(pending_row(page, "SKU-1")).to_contain_text("shop1")

    page.get_by_role("button", name="Dispatch").click()

    # the confirmation the UI gives: line gone and warehouse quantity updated
    expect(pending_row(page, "SKU-1")).to_have_count(0)
    expect(warehouse_qty_field(page, "SKU-1")).to_have_value("6")
    assert dialogs == []
    item.refresh_from_db()
    assert item.quantity == 6
    assert ShopItem.objects.get(shop_user=shop_user, item=item).quantity == 4
    # (UX-02: there is no explicit success message; the user must infer success
    #  from the row disappearing.)

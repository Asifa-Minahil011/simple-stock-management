"""
UC-2  Manager dispatches or cancels a pending transfer      (Workflow 2)

Actor: warehouse manager.  Preconditions: logged in as member of 'managers';
at least one TransferItem with ordered=True exists (sent by a shop user).
Postcondition (dispatch): warehouse quantity decreases and the shop user's
ShopItem quantity increases by the dispatched amount, and the TransferItem is
removed.  Postcondition (cancel): the TransferItem is removed; no stock moves.

Flows (see docs/01_use_cases.md):
  MAIN  dispatch the requested quantity
  A1    cancel the pending transfer
  A2    change the quantity, then dispatch (partial dispatch)
  A3    dispatch to a shop that already holds stock of the SKU (accumulates)
  E1    stock fell below the quantity before dispatch: rejected
  E2    quantity changed to 0: rejected
  E3    a shop user does not get dispatch controls
  E4    dispatching the same line twice (stale screen / replay) must not
        move stock twice   -> KNOWN DEFECT M3-F01, xfail(strict)
"""

import pytest
from playwright.sync_api import expect

from stock_manager.models import Item, ShopItem, TransferItem

from .helpers import (
    assert_no_dialog,
    pending_row,
    wait_for_dialog,
    warehouse_qty_field,
)

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]


@pytest.fixture
def ordered_transfer(make_item, shop_user, app_config):
    """Warehouse holds 10 x SKU-1; shop1 has sent a request for 4."""
    item = make_item(sku="SKU-1", description="Widget", quantity=10)
    TransferItem.objects.create(shop_user=shop_user, item=item, quantity=4, ordered=True)
    return item


class TestUC2Main:
    def test_main_dispatch(self, page, login, manager, shop_user, ordered_transfer):
        item = ordered_transfer
        login("manager")
        row = pending_row(page, "SKU-1")
        expect(row).to_contain_text("shop1")

        page.click("#dispatchButton-SKU-1")

        expect(row).to_have_count(0)  # line leaves the pending panel
        expect(warehouse_qty_field(page, "SKU-1")).to_have_value("6")  # result shown
        item.refresh_from_db()
        assert item.quantity == 6
        assert ShopItem.objects.get(shop_user=shop_user, item=item).quantity == 4
        assert not TransferItem.objects.filter(item=item).exists()


class TestUC2Alternatives:
    def test_a1_cancel_pending_transfer(self, page, login, manager, shop_user, ordered_transfer):
        item = ordered_transfer
        login("manager")

        page.click("#deleteButton-SKU-1")

        expect(pending_row(page, "SKU-1")).to_have_count(0)
        expect(warehouse_qty_field(page, "SKU-1")).to_have_value("10")
        item.refresh_from_db()
        assert item.quantity == 10
        assert not ShopItem.objects.filter(item=item).exists()
        assert not TransferItem.objects.filter(item=item).exists()

    def test_a2_change_quantity_then_dispatch(self, page, login, manager, shop_user, ordered_transfer):
        item = ordered_transfer
        login("manager")
        qty = page.locator("#quantity3-SKU-1")
        qty.fill("3")  # requested 4, manager sends only 3
        qty.blur()

        page.click("#dispatchButton-SKU-1")

        expect(pending_row(page, "SKU-1")).to_have_count(0)
        expect(warehouse_qty_field(page, "SKU-1")).to_have_value("7")
        item.refresh_from_db()
        assert item.quantity == 7
        assert ShopItem.objects.get(shop_user=shop_user, item=item).quantity == 3

    def test_a3_dispatch_accumulates_on_existing_shop_stock(
        self, page, login, manager, shop_user, ordered_transfer
    ):
        item = ordered_transfer
        ShopItem.objects.create(shop_user=shop_user, item=item, quantity=5)
        login("manager")

        page.click("#dispatchButton-SKU-1")

        expect(pending_row(page, "SKU-1")).to_have_count(0)
        assert ShopItem.objects.get(shop_user=shop_user, item=item).quantity == 9  # 5 + 4
        assert ShopItem.objects.filter(shop_user=shop_user, item=item).count() == 1
        item.refresh_from_db()
        assert item.quantity == 6


class TestUC2Exceptions:
    def test_e1_insufficient_stock_at_dispatch(
        self, page, login, manager, shop_user, ordered_transfer, dialogs
    ):
        item = ordered_transfer
        login("manager")
        # Stock is reduced by another action after the request was made (3 < 4).
        Item.objects.filter(pk=item.pk).update(quantity=3)
        page.click("#dispatchButton-SKU-1")

        wait_for_dialog(page, dialogs)
        assert dialogs == ["Not enough stock to transfer"]
        item.refresh_from_db()
        assert item.quantity == 3  # unchanged
        assert not ShopItem.objects.filter(item=item).exists()
        t = TransferItem.objects.get(item=item)  # request still pending
        assert (t.quantity, t.ordered) == (4, True)

    def test_e2_zero_quantity_is_rejected(
        self, page, login, manager, shop_user, ordered_transfer, dialogs
    ):
        item = ordered_transfer
        login("manager")
        qty = page.locator("#quantity3-SKU-1")
        qty.fill("0")  # boundary: just below the minimum of 1
        qty.blur()

        page.click("#dispatchButton-SKU-1")

        wait_for_dialog(page, dialogs)
        assert dialogs == ["Quantity must be a positive integer."]
        item.refresh_from_db()
        assert item.quantity == 10
        assert not ShopItem.objects.filter(item=item).exists()
        assert TransferItem.objects.filter(item=item).count() == 1

    def test_e3_shop_user_has_no_dispatch_control(
        self, page, login, shop_user, ordered_transfer
    ):
        login("shop1")
        expect(pending_row(page, "SKU-1")).to_be_visible()
        expect(page.locator(".dispatch-btn")).to_have_count(0)
        expect(page.locator("#updateModeSwitch")).to_be_hidden()  # no manager tools

    @pytest.mark.xfail(
        strict=True,
        reason="M3-F01: /api/complete-transfer/ never checks that a pending "
        "TransferItem exists, so a replayed/stale dispatch moves stock again",
    )
    def test_e4_replayed_dispatch_must_not_move_stock_twice(
        self, page, login, manager, shop_user, ordered_transfer, live_server
    ):
        item = ordered_transfer
        login("manager")
        # First dispatch happens (e.g. in another tab); this page is now stale.
        csrf = page.evaluate(
            "document.cookie.split('; ').find(r => r.startsWith('csrftoken='))"
            ".split('=')[1]"
        )
        first = page.request.post(
            f"{live_server.url}/api/complete-transfer/",
            data={"sku": "SKU-1", "quantity": 4, "shop_user_id": "shop1", "cancel": False},
            headers={"X-CSRFToken": csrf},
        )
        assert first.ok
        # The stale row is still on screen; the manager clicks Dispatch again.
        page.click("#dispatchButton-SKU-1")
        page.wait_for_timeout(800)

        item.refresh_from_db()
        assert item.quantity == 6, "stock must be reduced exactly once"
        assert ShopItem.objects.get(shop_user=shop_user, item=item).quantity == 4

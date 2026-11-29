"""
UC-1  Shop user requests a warehouse-to-shop transfer      (Workflow 1)

Actor: shop user.  Preconditions: user is logged in as a member of
'shop_users'; the SKU exists, is active and has warehouse stock; maintenance
mode is off.
Postcondition (success): a TransferItem (shop user, SKU, quantity, ordered=True)
exists, warehouse and shop stock are UNCHANGED (stock moves only on dispatch).

Flows (see docs/01_use_cases.md):
  MAIN  enter quantity -> pending line -> Send Transfer Request
  A1    amend the quantity before sending
  A2    cancel the pending line before sending
  A3    request exactly all the stock in the warehouse (boundary)
  E1    quantity above warehouse stock is rejected
  E2    warehouse in maintenance mode: request rejected
  E3    Send Transfer Request with nothing pending
  E4    amend a line after it was sent
  E5    quantity of 0 is not accepted
"""

import pytest
from playwright.sync_api import expect

from stock_manager.models import Admin, Item, ShopItem, TransferItem

from .helpers import (
    assert_no_dialog,
    pending_row,
    request_units,
    wait_for_dialog,
)

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]


@pytest.fixture
def stocked(make_item, app_config):
    """One SKU with 10 units in the warehouse, maintenance mode off."""
    return make_item(sku="SKU-1", description="Widget", quantity=10)


def _assert_stock_unchanged(item, qty):
    item.refresh_from_db()
    assert item.quantity == qty, "warehouse stock must not change before dispatch"
    assert not ShopItem.objects.filter(item=item).exists(), (
        "shop stock must not change before dispatch"
    )


class TestUC1Main:
    def test_main_request_and_send(self, page, login, shop_user, stocked):
        login("shop1")

        request_units(page, "SKU-1", "4")
        row = pending_row(page, "SKU-1")
        expect(row).to_have_attribute("data-quantity", "4")
        expect(row).to_have_attribute("data-ordered", "false")
        # still editable / cancellable: not yet sent
        expect(page.locator("#deleteButton-SKU-1")).to_be_enabled()

        page.click("#submitTransferRequest")

        # result shown: line is locked in and highlighted
        expect(row).to_have_attribute("data-ordered", "true")
        expect(row).to_have_class("highlight-ordered")
        expect(page.locator("#deleteButton-SKU-1")).to_be_disabled()
        # postconditions
        t = TransferItem.objects.get(shop_user=shop_user, item=stocked)
        assert (t.quantity, t.ordered) == (4, True)
        assert TransferItem.objects.count() == 1
        _assert_stock_unchanged(stocked, 10)


class TestUC1Alternatives:
    def test_a1_amend_quantity_before_sending(self, page, login, shop_user, stocked, dialogs):
        login("shop1")
        request_units(page, "SKU-1", "3")
        expect(pending_row(page, "SKU-1")).to_have_attribute("data-quantity", "3")

        request_units(page, "SKU-1", "6")

        expect(pending_row(page, "SKU-1")).to_have_attribute("data-quantity", "6")
        expect(pending_row(page, "SKU-1")).to_have_count(1)  # amended, not duplicated
        assert_no_dialog(page, dialogs)
        t = TransferItem.objects.get(shop_user=shop_user, item=stocked)
        assert (t.quantity, t.ordered) == (6, False)
        _assert_stock_unchanged(stocked, 10)

    def test_a2_cancel_pending_line_before_sending(self, page, login, shop_user, stocked):
        login("shop1")
        request_units(page, "SKU-1", "3")
        expect(pending_row(page, "SKU-1")).to_be_visible()

        page.click("#deleteButton-SKU-1")

        expect(pending_row(page, "SKU-1")).to_have_count(0)
        assert not TransferItem.objects.filter(shop_user=shop_user).exists()
        _assert_stock_unchanged(stocked, 10)

    def test_a3_request_exactly_all_stock_is_allowed(self, page, login, shop_user, stocked, dialogs):
        login("shop1")

        request_units(page, "SKU-1", "10")  # boundary: quantity == stock

        expect(pending_row(page, "SKU-1")).to_have_attribute("data-quantity", "10")
        assert_no_dialog(page, dialogs)
        assert TransferItem.objects.get(shop_user=shop_user, item=stocked).quantity == 10
        _assert_stock_unchanged(stocked, 10)


class TestUC1Exceptions:
    def test_e1_quantity_above_stock_is_rejected(self, page, login, shop_user, stocked, dialogs):
        login("shop1")

        request_units(page, "SKU-1", "11")  # boundary: stock + 1

        wait_for_dialog(page, dialogs)
        assert dialogs == ["Not enough stock to transfer"]
        expect(pending_row(page, "SKU-1")).to_have_count(0)
        assert not TransferItem.objects.filter(shop_user=shop_user).exists()
        _assert_stock_unchanged(stocked, 10)

    def test_e2_maintenance_mode_blocks_request(self, page, login, shop_user, stocked, dialogs):
        login("shop1")
        field = page.locator('#itemTable1 input.xferQntField[data-sku="SKU-1"]')
        expect(field).to_be_enabled()
        # A manager switches maintenance mode on while this page is open.
        Admin.objects.filter(id=1).update(edit_lock=True)

        request_units(page, "SKU-1", "2")

        wait_for_dialog(page, dialogs)
        assert dialogs[0].startswith("Transfers are disabled as the warehouse is being maintained")
        assert not TransferItem.objects.filter(shop_user=shop_user).exists()
        _assert_stock_unchanged(stocked, 10)
        # after the page refreshes its status, the banner shows and the field is disabled
        page.click("#refreshWarehouse")
        expect(page.locator(".maintenanceMode")).to_be_visible()
        expect(field).to_be_disabled()

    def test_e3_send_with_nothing_pending(self, page, login, shop_user, stocked, dialogs):
        login("shop1")

        page.click("#submitTransferRequest")

        wait_for_dialog(page, dialogs)
        assert dialogs == ["There were no outstanding items to request!"]
        assert TransferItem.objects.count() == 0

    def test_e4_amend_after_sending_is_rejected(self, page, login, shop_user, stocked, dialogs):
        login("shop1")
        request_units(page, "SKU-1", "3")
        page.click("#submitTransferRequest")
        expect(pending_row(page, "SKU-1")).to_have_attribute("data-ordered", "true")

        request_units(page, "SKU-1", "5")

        wait_for_dialog(page, dialogs)
        assert dialogs[0].startswith("This item has already been ordered and is awaiting dispatch")
        t = TransferItem.objects.get(shop_user=shop_user, item=stocked)
        assert (t.quantity, t.ordered) == (3, True)  # unchanged

    def test_e5_zero_quantity_is_not_accepted(self, page, login, shop_user, stocked, dialogs):
        login("shop1")

        request_units(page, "SKU-1", "0")  # boundary: just below the minimum of 1

        expect(pending_row(page, "SKU-1")).to_have_count(0)
        assert not TransferItem.objects.filter(shop_user=shop_user).exists()
        # NOTE (usability finding UX-03): the app gives the user NO feedback here;
        # it only writes 'Enter more than 0!' to the browser console.
        assert_no_dialog(page, dialogs)

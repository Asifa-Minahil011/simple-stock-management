"""
API-level abuse checks found during the security review. Each xfail(strict=True)
test documents a REAL weakness in the baseline commit: it fails today and will
turn into an unexpected-pass (red) the moment the weakness is fixed, prompting
the team to remove the marker. IDs match docs/04_security_assessment.md.
"""
import pytest

from stock_manager.models import Item, ShopItem, TransferItem

pytestmark = pytest.mark.django_db

DISPATCH = "/api/complete-transfer/"


def _dispatch(client, qty, sku="S1"):
    return client.post(DISPATCH, {"sku": sku, "quantity": qty, "shop_user_id": "shop1", "cancel": False}, format="json")


@pytest.mark.xfail(strict=True, reason="M3-F01: dispatch does not require a pending TransferItem")
def test_f01a_dispatch_without_pending_request_is_rejected(manager_client, shop_user, make_item, app_config):
    item = make_item(sku="S1", quantity=10)
    r = _dispatch(manager_client, 3)
    item.refresh_from_db()
    assert r.status_code == 400 and item.quantity == 10 and not ShopItem.objects.exists()


@pytest.mark.xfail(strict=True, reason="M3-F01: replayed dispatch moves stock twice")
def test_f01b_replayed_dispatch_moves_stock_once(manager_client, shop_user, make_item, app_config):
    item = make_item(sku="S1", quantity=10)
    TransferItem.objects.create(shop_user=shop_user, item=item, quantity=2, ordered=True)
    _dispatch(manager_client, 2)
    _dispatch(manager_client, 2)  # replay
    item.refresh_from_db()
    assert item.quantity == 8 and ShopItem.objects.get(item=item).quantity == 2


@pytest.mark.xfail(strict=True, reason="M3-F02: shop user can cancel a request already sent to the warehouse")
def test_f02_shop_user_cannot_cancel_after_sending(shop_client, shop_user, make_item, app_config):
    item = make_item(sku="S1", quantity=10)
    TransferItem.objects.create(shop_user=shop_user, item=item, quantity=2, ordered=True)
    r = shop_client.post(DISPATCH, {"sku": "S1", "shop_user_id": "shop1", "cancel": True}, format="json")
    assert r.status_code in (400, 403) and TransferItem.objects.filter(item=item).exists()


@pytest.mark.xfail(strict=True, reason="M3-F03: a soft-deleted (inactive) item can still be requested")
def test_f03_inactive_item_cannot_be_requested(shop_client, shop_user, make_item, app_config):
    make_item(sku="S2", quantity=5, is_active=False)
    r = shop_client.post("/api/transfer/", {"sku": "S2", "transfer_quantity": 1}, format="json")
    assert r.status_code == 404 and not TransferItem.objects.exists()


@pytest.mark.xfail(strict=True, reason="M3-F04: cancelling a non-existent transfer answers 'unexpected error' (and logs a stack trace) instead of 404")
def test_f04_cancel_missing_transfer_is_a_clean_404(manager_client, shop_user, make_item, app_config):
    make_item(sku="S1", quantity=10)
    r = manager_client.post(DISPATCH, {"sku": "S1", "shop_user_id": "shop1", "cancel": True}, format="json")
    assert r.status_code == 404

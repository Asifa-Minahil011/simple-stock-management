"""
Controlled failure-and-recovery tests for STATE-CHANGING operations (brief section 5).

Pattern for each: (1) make a dependency fail part-way through the write using a test
double, (2) verify the persisted state after the failure, (3) restore the dependency,
(4) retry, (5) assert the expected final state and that no duplicate records exist.

REC-1  Dispatch (POST /api/complete-transfer/): the write to the shop's stock fails
       AFTER the warehouse stock was already decremented, inside the transaction. The
       database becomes unavailable ('database is locked').
REC-2  Send Transfer Request (POST /api/submit-transfer-request/): the notification
       e-mail dependency raises before the 'ordered' flag is written.
"""
from unittest import mock

import pytest
from django.db import OperationalError

from stock_manager.models import Item, ShopItem, TransferItem

pytestmark = pytest.mark.django_db

DISPATCH = "/api/complete-transfer/"
PAYLOAD = {"sku": "SKU-1", "quantity": 4, "shop_user_id": "shop1", "cancel": False}


def _snapshot(item, shop_user):
    item.refresh_from_db()
    return {
        "warehouse_qty": item.quantity,
        "shop_rows": ShopItem.objects.filter(shop_user=shop_user, item=item).count(),
        "shop_qty": sum(ShopItem.objects.filter(shop_user=shop_user, item=item).values_list("quantity", flat=True)),
        "pending": TransferItem.objects.filter(shop_user=shop_user, item=item).count(),
        "pending_ordered": list(TransferItem.objects.filter(shop_user=shop_user, item=item).values_list("ordered", flat=True)),
    }


def test_rec1_dispatch_survives_database_failure_mid_write(manager_client, shop_user, make_item, app_config):
    item = make_item(sku="SKU-1", quantity=10)
    TransferItem.objects.create(shop_user=shop_user, item=item, quantity=4, ordered=True)

    # ---- inject the failure: shop-stock write fails after the warehouse UPDATE ran
    with mock.patch.object(
        ShopItem.objects, "get_or_create", side_effect=OperationalError("database is locked")
    ):
        failed = manager_client.post(DISPATCH, PAYLOAD, format="json")

    assert failed.status_code == 400  # the app reports a failure (generic message)
    # persisted state after failure: the transaction rolled back COMPLETELY
    assert _snapshot(item, shop_user) == {
        "warehouse_qty": 10,            # not decremented
        "shop_rows": 0, "shop_qty": 0,  # nothing credited to the shop
        "pending": 1, "pending_ordered": [True],  # request still waiting
    }

    # ---- dependency restored: retry the same request
    ok = manager_client.post(DISPATCH, PAYLOAD, format="json")

    assert ok.status_code == 200
    assert _snapshot(item, shop_user) == {
        "warehouse_qty": 6,             # decremented exactly once
        "shop_rows": 1, "shop_qty": 4,  # one row, no duplicate
        "pending": 0, "pending_ordered": [],
    }


def test_rec2_send_request_survives_notification_failure(shop_client, shop_user, make_item, app_config):
    item = make_item(sku="SKU-1", quantity=10)
    TransferItem.objects.create(shop_user=shop_user, item=item, quantity=3, ordered=False)

    # ---- inject the failure: the e-mail dependency blows up before the write
    with mock.patch("stock_manager.views.SendEmail") as email:
        email.return_value.compose.side_effect = ConnectionError("mail server unavailable")
        failed = shop_client.post("/api/submit-transfer-request/", {}, format="json")

    assert failed.status_code == 400
    snap = _snapshot(item, shop_user)
    assert snap["pending"] == 1 and snap["pending_ordered"] == [False]  # NOT marked as sent
    assert snap["warehouse_qty"] == 10

    # ---- dependency restored: retry
    ok = shop_client.post("/api/submit-transfer-request/", {}, format="json")

    assert ok.status_code == 200
    snap = _snapshot(item, shop_user)
    assert snap["pending"] == 1 and snap["pending_ordered"] == [True]  # exactly one record, now sent
    assert TransferItem.objects.count() == 1
    # a second retry must not create duplicates or error out in a way that changes state
    again = shop_client.post("/api/submit-transfer-request/", {}, format="json")
    assert again.status_code == 400  # 'no outstanding items'
    assert TransferItem.objects.count() == 1 and snap["warehouse_qty"] == 10

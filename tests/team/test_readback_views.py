"""
Member 1: read-back of the shared records used by both workflows.
 - TransferItemViewSet: a manager sees only ordered requests; a shop user sees only their own.
 - ShopItemViewSet:     a shop user sees only their own shop stock.
 - get_edit_lock_status: maintenance mode state (rule R2) can be read.
"""
import pytest
from django.urls import reverse
from stock_manager.models import Admin, ShopItem, TransferItem


def skus(response):
    return [row["item"]["sku"] if isinstance(row.get("item"), dict) else row.get("item_sku", row.get("sku"))
            for row in response.json()["results"]]


@pytest.fixture
def pending(shop_user, other_shop_user, make_item, app_config):
    a = make_item(sku="A-10", description="Alpha", quantity=50)
    b = make_item(sku="B-2", description="Bravo", quantity=50)
    c = make_item(sku="C-1", description="Charlie", quantity=50)
    TransferItem.objects.create(shop_user=shop_user, item=a, quantity=5, ordered=True)
    TransferItem.objects.create(shop_user=shop_user, item=b, quantity=20, ordered=False)
    TransferItem.objects.create(shop_user=other_shop_user, item=c, quantity=7, ordered=True)
    return a, b, c


def test_manager_sees_only_ordered_requests(manager_client, pending):
    r = manager_client.get("/api/transfer_items/")
    assert r.status_code == 200
    assert sorted(skus(r)) == ["A-10", "C-1"]


def test_shop_user_sees_only_own_requests(shop_client, pending):
    r = shop_client.get("/api/transfer_items/")
    assert r.status_code == 200
    assert sorted(skus(r)) == ["A-10", "B-2"]


def test_transfer_list_requires_login(api_client, pending):
    assert api_client.get("/api/transfer_items/").status_code in (401, 403)


def test_transfer_list_search(shop_client, pending):
    r = shop_client.get("/api/transfer_items/?search=bravo")
    assert skus(r) == ["B-2"]


@pytest.mark.parametrize("ordering,expected", [
    ("sku", ["A-10", "B-2"]),
    ("-sku", ["B-2", "A-10"]),
    ("quantity", ["A-10", "B-2"]),
    ("-quantity", ["B-2", "A-10"]),
    ("last_updated", None),
    ("-last_updated", None),
])
def test_transfer_list_ordering(shop_client, pending, ordering, expected):
    r = shop_client.get(f"/api/transfer_items/?ordering={ordering}")
    assert r.status_code == 200
    if expected is not None:
        assert skus(r) == expected


def test_shop_stock_lists_only_own_items(shop_client, shop_user, other_shop_user, make_item, app_config):
    a = make_item(sku="A-10", description="Alpha")
    b = make_item(sku="B-2", description="Bravo")
    ShopItem.objects.create(shop_user=shop_user, item=a, quantity=3)
    ShopItem.objects.create(shop_user=shop_user, item=b, quantity=9)
    ShopItem.objects.create(shop_user=other_shop_user, item=a, quantity=100)
    r = shop_client.get("/api/shop_items/")
    assert r.status_code == 200
    assert sorted(skus(r)) == ["A-10", "B-2"]
    assert sorted(row["quantity"] for row in r.json()["results"]) == [3, 9]


@pytest.mark.parametrize("query,expected", [
    ("search=bravo", ["B-2"]),
    ("ordering=sku", ["A-10", "B-2"]),
    ("ordering=-sku", ["B-2", "A-10"]),
    ("ordering=quantity", ["A-10", "B-2"]),
    ("ordering=-quantity", ["B-2", "A-10"]),
    ("ordering=last_updated", None),
    ("ordering=-last_updated", None),
])
def test_shop_stock_search_and_ordering(shop_client, shop_user, make_item, app_config, query, expected):
    a = make_item(sku="A-10", description="Alpha")
    b = make_item(sku="B-2", description="Bravo")
    ShopItem.objects.create(shop_user=shop_user, item=a, quantity=3)
    ShopItem.objects.create(shop_user=shop_user, item=b, quantity=9)
    r = shop_client.get(f"/api/shop_items/?{query}")
    assert r.status_code == 200
    if expected is not None:
        assert skus(r) == expected


def test_edit_lock_status_reflects_setting(shop_client, app_config):
    assert shop_client.get(reverse("get_edit_lock_status")).json() == {"edit_lock": False}
    Admin.objects.filter(id=1).update(edit_lock=True)
    assert shop_client.get(reverse("get_edit_lock_status")).json() == {"edit_lock": True}

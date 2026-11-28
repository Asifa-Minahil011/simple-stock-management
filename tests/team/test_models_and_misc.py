"""
Member 1: remaining server-side logic touched by the two workflows:
Admin configuration getters, Item price validation, string forms of the shared records,
the current-user endpoint (role information) and the app-config endpoint.
"""
import pytest
from django.urls import reverse
from stock_manager.models import Admin, Item, ShopItem, TransferItem


# ---- Admin configuration getters (defaults without a row, stored value with a row) ----
def test_admin_getters_defaults_without_config_row(db):
    assert Admin.is_edit_locked() is False
    assert Admin.is_allow_updoads() is False
    assert Admin.is_allow_upload_deletions() is False
    assert Admin.is_allow_email_notifications() is False
    assert Admin.get_records_per_page() == 25


def test_admin_getters_read_stored_values(db):
    Admin.objects.create(id=1, edit_lock=True, allow_uploads=True, allow_upload_deletions=True,
                         allow_email_notifications=True, records_per_page=7)
    assert Admin.is_edit_locked() is True
    assert Admin.is_allow_updoads() is True
    assert Admin.is_allow_upload_deletions() is True
    assert Admin.is_allow_email_notifications() is True
    assert Admin.get_records_per_page() == 7


def test_admin_string_form(db):
    assert str(Admin.objects.create(id=1)) == "Configuration Options"


# ---- Item price validation and string forms ----
@pytest.mark.parametrize("bad_price", ["abc", "-5", None])
def test_item_rejects_invalid_retail_price(db, bad_price):
    with pytest.raises(ValueError):
        Item.objects.create(sku="X", description="Bad", retail_price=bad_price, quantity=1)


def test_item_price_is_rounded_half_up_to_two_places(db):
    item = Item.objects.create(sku="X", description="Round", retail_price="1.005", quantity=1)
    item.refresh_from_db()
    assert str(item.retail_price) == "1.01"


def test_string_forms_of_shared_records(shop_user, make_item):
    item = make_item(sku="A-1")
    assert str(item) == "A-1 (Active)"
    item.is_active = False
    assert str(item) == "A-1 (Inactive)"
    assert str(ShopItem.objects.create(shop_user=shop_user, item=item, quantity=1)) == "shop1 - A-1"
    assert str(TransferItem.objects.create(shop_user=shop_user, item=item, quantity=1)) == "shop1 - A-1"


# ---- current user and app config endpoints ----
def test_get_user_returns_roles_for_logged_in_user(shop_client, shop_user):
    r = shop_client.get(reverse("get_user"))
    assert r.status_code == 200
    body = r.json()
    assert body["username"] == "shop1"
    assert body["groups"] == ["shop_users"]


def test_get_user_anonymous_is_refused(api_client):
    # DRF's project-wide IsAuthenticated default stops anonymous callers (403 with session auth)
    # before the view's own 401 branch can run.
    assert api_client.get(reverse("get_user")).status_code in (401, 403)


def test_app_config_defaults_and_stored(shop_client, db):
    assert shop_client.get(reverse("app_config")).json()["records_per_page"] == 25
    Admin.objects.create(id=1, records_per_page=9)
    assert shop_client.get(reverse("app_config")).json()["records_per_page"] == 9

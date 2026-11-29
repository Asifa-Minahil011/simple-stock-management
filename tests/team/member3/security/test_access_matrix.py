"""
Defensive security checks (brief section 4) - repeatable role checks driven
through a real logged-in browser session (Playwright), on the local copy with
synthetic data and test accounts only.

Access matrix (R = role, A = action; ALLOW/DENY is the EXPECTED decision):

 ID   Role       Action (route)                                         Expect
 AC1  shop_user  request a transfer        POST /api/transfer/            ALLOW 200
 AC2  manager    request a transfer        POST /api/transfer/            DENY  403
 AC3  shop_user  dispatch a transfer       POST /api/complete-transfer/   DENY  403
 AC4  manager    dispatch a transfer       POST /api/complete-transfer/   ALLOW 200
 AC5  shop_user  cancel ANOTHER shop's     POST /api/complete-transfer/   DENY  403
                 transfer (IDOR check)
 AC6  shop_user  toggle maintenance mode   POST /api/set_edit_lock_status/ DENY 403
 AC7  shop_user  list pending transfers    GET  /api/transfer_items/      ALLOW, own rows only
 AC8  anonymous  open dashboard / call API GET / , POST /api/transfer/    DENY (302 login / 403)
 AC9  any        state-changing call without CSRF token                   DENY  403
"""

import pytest
expect = pytest.importorskip("playwright.sync_api").expect

from stock_manager.models import Admin, Item, ShopItem, TransferItem

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]


@pytest.fixture
def world(make_item, shop_user, other_shop_user, manager, app_config):
    item = make_item(sku="SKU-1", description="Widget", quantity=10)
    return item


def _csrf(page):
    return page.evaluate(
        "document.cookie.split('; ').find(r => r.startsWith('csrftoken=')).split('=')[1]"
    )


def _post(page, live_server, path, data):
    return page.request.post(
        f"{live_server.url}{path}", data=data, headers={"X-CSRFToken": _csrf(page)}
    )


def _body(resp):
    try:
        return resp.json()
    except Exception:
        return resp.text()[:120]


def test_ac1_shop_user_may_request_transfer(page, login, live_server, world, shop_user, record):
    login("shop1")
    r = _post(page, live_server, "/api/transfer/", {"sku": "SKU-1", "transfer_quantity": 2})
    record("AC1", "shop_user", "POST /api/transfer/ (request 2 x SKU-1)", "200", str(r.status),
           f"body={_body(r)}; TransferItems={TransferItem.objects.count()}")
    assert r.status == 200
    assert TransferItem.objects.filter(shop_user=shop_user, item=world, quantity=2).exists()


def test_ac2_manager_may_not_request_transfer(page, login, live_server, world, manager, record):
    login("manager")
    r = _post(page, live_server, "/api/transfer/", {"sku": "SKU-1", "transfer_quantity": 2})
    record("AC2", "manager", "POST /api/transfer/ (request 2 x SKU-1)", "403", str(r.status),
           f"body={_body(r)}; TransferItems={TransferItem.objects.count()}")
    assert r.status == 403
    assert TransferItem.objects.count() == 0


def test_ac3_shop_user_may_not_dispatch(page, login, live_server, world, shop_user, record):
    TransferItem.objects.create(shop_user=shop_user, item=world, quantity=3, ordered=True)
    login("shop1")
    r = _post(page, live_server, "/api/complete-transfer/",
              {"sku": "SKU-1", "quantity": 3, "shop_user_id": "shop1", "cancel": False})
    world.refresh_from_db()
    record("AC3", "shop_user", "POST /api/complete-transfer/ (dispatch own request)", "403",
           str(r.status), f"body={_body(r)}; warehouse_qty={world.quantity}")
    assert r.status == 403
    assert world.quantity == 10
    assert not ShopItem.objects.exists()


def test_ac4_manager_may_dispatch(page, login, live_server, world, shop_user, record):
    TransferItem.objects.create(shop_user=shop_user, item=world, quantity=3, ordered=True)
    login("manager")
    r = _post(page, live_server, "/api/complete-transfer/",
              {"sku": "SKU-1", "quantity": 3, "shop_user_id": "shop1", "cancel": False})
    world.refresh_from_db()
    record("AC4", "manager", "POST /api/complete-transfer/ (dispatch 3)", "200", str(r.status),
           f"body={_body(r)}; warehouse_qty={world.quantity}")
    assert r.status == 200
    assert world.quantity == 7


def test_ac5_shop_user_may_not_cancel_another_shops_transfer(
    page, login, live_server, world, shop_user, other_shop_user, record
):
    TransferItem.objects.create(shop_user=other_shop_user, item=world, quantity=3, ordered=False)
    login("shop1")
    r = _post(page, live_server, "/api/complete-transfer/",
              {"sku": "SKU-1", "shop_user_id": "shop2", "cancel": True})
    record("AC5", "shop_user", "POST /api/complete-transfer/ cancel shop2's transfer", "403",
           str(r.status), f"body={_body(r)}; shop2 transfer still exists="
           f"{TransferItem.objects.filter(shop_user=other_shop_user).exists()}")
    assert r.status == 403
    assert TransferItem.objects.filter(shop_user=other_shop_user).exists()


def test_ac6_shop_user_may_not_toggle_maintenance_mode(page, login, live_server, world, record):
    login("shop1")
    r = _post(page, live_server, "/api/set_edit_lock_status/", {"edit_lock_status": True})
    record("AC6", "shop_user", "POST /api/set_edit_lock_status/", "403", str(r.status),
           f"body={_body(r)}; edit_lock={Admin.is_edit_locked()}")
    assert r.status == 403
    assert Admin.is_edit_locked() is False


def test_ac7_shop_user_sees_only_own_pending_transfers(
    page, login, live_server, world, shop_user, other_shop_user, record
):
    TransferItem.objects.create(shop_user=shop_user, item=world, quantity=1)
    TransferItem.objects.create(shop_user=other_shop_user, item=world, quantity=2)
    login("shop1")
    r = page.request.get(f"{live_server.url}/api/transfer_items/")
    users = {row["shop_user"]["username"] for row in r.json()["results"]}
    record("AC7", "shop_user", "GET /api/transfer_items/ (two shops have pending rows)",
           "only shop1", "only shop1" if users == {"shop1"} else f"users={users}",
           f"status={r.status}; usernames returned={sorted(users)}")
    assert r.status == 200 and users == {"shop1"}


def test_ac8_anonymous_is_denied(page, live_server, world, record):
    page.goto(f"{live_server.url}/")
    page.wait_for_url(f"{live_server.url}/accounts/login/?next=/")
    r = page.request.post(f"{live_server.url}/api/transfer/",
                          data={"sku": "SKU-1", "transfer_quantity": 1})
    record("AC8", "anonymous", "GET / and POST /api/transfer/", "login redirect + 403",
           f"login redirect + {r.status}", f"dashboard redirected to {page.url}; api body={_body(r)}")
    assert r.status in (401, 403)
    assert TransferItem.objects.count() == 0


def test_ac9_state_change_without_csrf_token_is_denied(page, login, live_server, world, record):
    login("shop1")
    r = page.request.post(f"{live_server.url}/api/transfer/",
                          data={"sku": "SKU-1", "transfer_quantity": 1})  # no X-CSRFToken
    record("AC9", "shop_user", "POST /api/transfer/ without X-CSRFToken", "403", str(r.status),
           f"body={_body(r)}; TransferItems={TransferItem.objects.count()}")
    assert r.status == 403
    assert TransferItem.objects.count() == 0


def test_ui_role_controls_are_hidden(page, login, world, shop_user, manager, record):
    """UI-level view of the matrix: shop user sees no manager tools (screenshot kept)."""
    login("shop1")
    hidden = all(
        not page.locator(sel).is_visible()
        for sel in ("#updateModeSwitch", "#addItemSection", "#uploadStockDataButton")
    )
    page.screenshot(path="tests/team/member3/evidence/shop_user_dashboard.png")
    record("AC10", "shop_user", "UI: manager-only controls visible?", "hidden", "hidden" if hidden else "visible",
           "screenshot: evidence/shop_user_dashboard.png (UI hiding is not itself an access control)")
    assert hidden

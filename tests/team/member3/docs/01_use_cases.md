# Member 3 - Use case specifications (brief §2 "Browser end to end", rubric "Use case specification" 3 + "Use case test automation" 6)

System under test: Simpler Stock Management (Django), stock-transfer module. Group baseline `ce90315b`; my runs were made on the newer upstream commit `f22cf6be` (see the report's baseline note).
Workflows: **W1** shop user requests a warehouse-to-shop transfer · **W2** manager dispatches or cancels a pending transfer.
Shared record: `Item.quantity` (W1 reads it for the stock check; W2 decrements it) and `TransferItem` (W1 creates it, W2 consumes it).

Business rules the flows exercise (align the numbering with the group's registered rules in the shared Google Sheet):

| ID | Rule | Kind | Where in source |
|---|---|---|---|
| BR1 | A transfer quantity must be a whole number **>= 1** | boundary (0 / 1 / 2) | `views.transfer_item`, `transfer_to_shop` |
| BR2 | A transfer quantity must not exceed warehouse stock (`quantity <= stock`) | boundary (stock-1 / stock / stock+1) | `transfer_to_shop` |
| BR3 | A request is accepted only if the user is in `shop_users` **and** maintenance mode is off | decision, 2 Boolean conditions | `views.transfer_item` |
| BR4 | A line moves *pending -> sent -> dispatched/cancelled*; after sending, the shop user may not amend it | state change | `TransferItem.ordered`, `transfer_to_shop` |

Roles: **shop user** (group `shop_users`), **manager** (group `managers`).

---

## UC-1 Shop user requests a transfer (W1)

| | |
|---|---|
| Actor | Shop user |
| Preconditions | Logged in as `shop_users`; SKU exists, active, warehouse stock > 0; maintenance mode off |
| Trigger | User types a quantity in the SKU's "Transfer Qnt" field (saved when the field loses focus) |
| Postconditions (success) | One `TransferItem(shop_user, SKU, quantity, ordered=True)`; warehouse and shop stock **unchanged** (stock moves only on dispatch); line shown highlighted with Cancel disabled |

**Main flow:** 1. Enter quantity -> 2. Line appears in *Transfers Pending* (ordered=false) -> 3. Click *Send Transfer Request* -> 4. Line becomes ordered, highlighted, Cancel disabled.

| Flow | Description | Expected result | Test |
|---|---|---|---|
| A1 | Amend quantity before sending (3 then 6) | Same single line, quantity 6, no alert | `test_a1_amend_quantity_before_sending` |
| A2 | Cancel the pending line before sending | Line removed, no TransferItem, stock unchanged | `test_a2_cancel_pending_line_before_sending` |
| A3 | Request exactly all stock (10 of 10) - upper boundary | Accepted | `test_a3_request_exactly_all_stock_is_allowed` |
| E1 | Quantity above stock (11 of 10) | Alert "Not enough stock to transfer"; no TransferItem | `test_e1_quantity_above_stock_is_rejected` |
| E2 | Maintenance mode switched on while the page is open | Alert "Transfers are disabled as the warehouse is being maintained..."; after refresh banner shown, field disabled | `test_e2_maintenance_mode_blocks_request` |
| E3 | *Send Transfer Request* with nothing pending | Alert "There were no outstanding items to request!" | `test_e3_send_with_nothing_pending` |
| E4 | Amend a line after it was sent | Alert "This item has already been ordered..."; quantity unchanged | `test_e4_amend_after_sending_is_rejected` |
| E5 | Quantity 0 (just below minimum) | No line created; **no message shown** (finding UX-03) | `test_e5_zero_quantity_is_not_accepted` |

Main-flow test: `test_main_request_and_send`. File: `e2e/test_uc1_request_transfer.py`.

## UC-2 Manager dispatches or cancels a pending transfer (W2)

| | |
|---|---|
| Actor | Manager |
| Preconditions | Logged in as `managers`; at least one TransferItem with `ordered=True` |
| Trigger | Manager clicks *Dispatch* (or *Cancel*) on a pending line |
| Postconditions (dispatch) | Warehouse quantity -= dispatched; shop user's `ShopItem` quantity += dispatched (one row per shop/SKU); the TransferItem is removed |
| Postconditions (cancel) | TransferItem removed; no stock moves |

**Main flow:** 1. Open dashboard, see request with the shop's name -> 2. Click *Dispatch* -> 3. Line disappears, warehouse quantity shown reduced.

| Flow | Description | Expected result | Test |
|---|---|---|---|
| A1 | Cancel instead of dispatch | Line removed; warehouse 10 unchanged; no ShopItem | `test_a1_cancel_pending_transfer` |
| A2 | Edit quantity 4 -> 3 then dispatch (partial) | Warehouse 7, shop 3 | `test_a2_change_quantity_then_dispatch` |
| A3 | Shop already holds 5 of the SKU | Shop total 9 in a single row | `test_a3_dispatch_accumulates_on_existing_shop_stock` |
| E1 | Stock fell to 3 after a request for 4 | Alert "Not enough stock to transfer"; nothing changes, request stays pending | `test_e1_insufficient_stock_at_dispatch` |
| E2 | Quantity edited to 0 | Alert "Quantity must be a positive integer."; nothing changes | `test_e2_zero_quantity_is_rejected` |
| E3 | A shop user opens the same screen | No Dispatch button, no manager tools | `test_e3_shop_user_has_no_dispatch_control` |
| E4 | A dispatch is repeated (stale screen / replay) | **Expected:** rejected, stock moved once. **Observed:** stock moved twice (10 -> 2) | `test_e4_replayed_dispatch_must_not_move_stock_twice` (`xfail strict`, defect **M3-F01**) |

Main-flow test: `test_main_dispatch`. File: `e2e/test_uc2_manager_dispatch.py`.

Every test asserts (a) what the screen shows and (b) the **postconditions** in the database (Item, ShopItem, TransferItem).

## Requirements-to-flow trace (Member 3 part of the shared traceability matrix)

| Requirement | Flows |
|---|---|
| FR: shop user can request units of an item | UC1-Main, A1, A3 |
| FR: shop user can amend/cancel before sending | UC1-A1, A2 |
| FR: request rejected above available stock | UC1-E1, UC2-E1 |
| FR: no transfers during maintenance | UC1-E2 |
| FR: sent request cannot be amended | UC1-E4 |
| FR: manager dispatches pending transfer, stock moves | UC2-Main, A2, A3 |
| FR: manager cancels a pending transfer | UC2-A1 |
| FR: dispatch quantity must be positive | UC2-E2, UC1-E5 |
| FR: only managers dispatch | UC2-E3 + `security/test_access_matrix.py` AC3/AC4 |

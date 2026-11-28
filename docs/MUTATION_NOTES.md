# Mutation testing: mutmut on transfer_to_shop

Tool: mutmut 3.8.1, WSL Ubuntu 24, Python 3.12, run with --max-children 1.
Scope: transfer_to_shop (70 mutants). mutmut produced no mutants for the three @api_view functions
(transfer_item, complete_transfer, submit_transfer_request), which are covered by the custom operators.
Other mutants generated for views.py (item catalogue and list views) were not run: outside the workflows.
Score before: 49 killed / 70 = 70%. After the new tests (tests/team/test_mutation_kills.py): 70 / 70 = 100%.

## The 21 surviving mutants (first run) and how each was resolved

| Mutant | Change | Label | Why it survived | Killed by |
|---|---|---|---|---|
| 3 | default manager=False becomes True | equivalent through the API, killable by a direct call | every API caller passes manager explicitly or checks the lock first | test_direct_call_default_manager_is_false_when_locked |
| 6 | maintenance message becomes None | weak assertion | tests check the status code, not the message | test_locked_shop_user_cancel_gets_exact_maintenance_message |
| 7 | maintenance message gets XX added at both ends | weak assertion | same | same |
| 8 | maintenance message lower-cased | weak assertion | same | same |
| 9 | maintenance message upper-cased | weak assertion | same | same |
| 13 | cancel lookup loses the item filter | missing test | no test had two pending items for one user | test_cancel_one_item_leaves_users_other_pending_item |
| 14 | cancel lookup loses the shop_user filter | missing test | no test had two users with the same item pending | test_cancel_for_one_user_leaves_other_users_pending_same_item |
| 20 | zero-quantity message gets XX at both ends | weak assertion | the test matched only the substring "greater than zero" | test_direct_zero_quantity_exact_message |
| 21 | zero-quantity message lower-cased | weak assertion | same | same |
| 24 | not-enough-stock message becomes None | weak assertion | status code checked, not the text | test_request_over_stock_exact_message |
| 25 | not-enough-stock message gets XX added | weak assertion | same | same |
| 26 | not-enough-stock message lower-cased | weak assertion | same | same |
| 27 | not-enough-stock message upper-cased | weak assertion | same | same |
| 34 | already-ordered message becomes None | weak assertion | status code checked, not the text | test_amend_after_order_exact_message |
| 35 | already-ordered message gets XX added | weak assertion | same | same |
| 36 | already-ordered message lower-cased | weak assertion | same | same |
| 37 | already-ordered message upper-cased | weak assertion | same | same |
| 45 | dispatch stock update loses the pk filter (would reduce every item) | missing test | no test had a second item with enough stock | test_dispatch_reduces_only_the_dispatched_item |
| 53 | race-guard message gets XX added | weak assertion | the test matched only the substring "Not enough stock" | test_dispatch_race_guard_exact_message |
| 69 | dispatch deletes the user's pending records for all items | missing test | no test had a second pending item | test_dispatch_keeps_users_other_pending_item |
| 70 | dispatch deletes all users' pending records for the item | missing test | no test had a second user pending | test_dispatch_keeps_other_users_pending_same_item |

Totals: 15 weak assertions, 5 missing tests, 1 equivalent-through-the-API (killed by a direct call).
No mutant was left as a true equivalent mutant.

Lesson: parallel mutmut runs gave false kills (70 killed) because the test settings use one shared
SQLite test file; the valid runs use --max-children 1.
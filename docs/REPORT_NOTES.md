## MCC and MC/DC: permission rule in complete_transfer

Source: stock_manager/views.py, lines 429-443.
Conditions:
- M = requester is a manager
- C = cancel flag is the string "true"
- O = target shop user is the requester
Rule: permission granted = M or (C and O)

| Row | M | C | O | Outcome |
|-----|---|---|---|---------|
| 1 | F | F | F | denied (403) |
| 2 | F | F | T | denied (403) |
| 3 | F | T | F | denied (403) |
| 4 | F | T | T | allowed |
| 5 | T | F | F | allowed |
| 6 | T | F | T | allowed |
| 7 | T | T | F | allowed |
| 8 | T | T | T | allowed |

MC/DC pairs (only one condition changes and the outcome changes):
- M: rows 3 and 7
- C: rows 2 and 4
- O: rows 3 and 4
Minimal set: rows 2, 3, 4, 7 (n + 1 = 4 tests).

Tests: tests/team/test_mcc_permission.py (one test per row, ids MCC-row1 to MCC-row8).
Result: 45 passed, 1 failed in 4.99s (run on 2026-11-27, Python 3.13, Windows).
The failure is test_candidate_defect_json_boolean_cancel_is_treated_as_cancel (expected).
Evidence: docs/evidence/2026-11-27_team_tests_45pass_1fail.png
## SonarQube results

Run: 2026-11-27, SonarQube Community Build v26.11 (MQR mode), local Docker, scanner sonarsource/sonar-scanner-cli.
Scope: stock_manager, ssm, email_service (migrations and static excluded). Coverage input: coverage.xml from tests/team.
Evidence: docs/evidence/ (screenshots of summary, issues list).

### Metrics (Overall Code)
| Metric | Value |
|---|---|
| Lines of code | 1.7k |
| Quality gate | Passed (default gate; analysis has warnings, details: to add) |
| Security | 3 open issues, rating B |
| Reliability | 2 open issues, rating C |
| Maintainability | 2 open issues, rating A |
| Coverage | 36.5% on 1k lines to cover |
| Duplications | 2.1% on 2.1k lines |
| Security hotspots | 0, rating A (metric marked deprecated) |
| Accepted issues | 0 |
| Technical debt | to add |
| Cyclomatic complexity | to add |

### Findings
3 distinct findings. In MQR mode one finding can count against several qualities, so the
counts above (3 + 2 + 2 = 7) are impact counts, not 7 separate issues.

| # | File, line | Rule | Impact |
|---|---|---|---|
| 1 | email_service/email.py L16 | Don't use pytz with Python 3.9+ | Security Low, Reliability Medium, Maintainability High |
| 2 | stock_manager/utils.py L12 | Don't use pytz with Python 3.9+ | Security Low, Reliability Medium, Maintainability High |
| 3 | stock_manager/views.py L241 | Explicitly specify the HTTP methods this endpoint accepts | Security Low |

### Analysis
1. pytz (findings 1 and 2): pytz is a direct dependency in the Pipfile. Python 3.9+ has the
   built-in zoneinfo module, so pytz is outdated. Risk: wrong results around daylight saving
   if used incorrectly. Fix: replace pytz with zoneinfo. To check: how the two files use it.
   Both files are outside the transfer workflows.
2. HTTP methods (finding 3): line 241 is the index page view. It has login_required and
   ensure_csrf_cookie but does not restrict the HTTP methods. Risk is low because it only
   renders a page. Fix: add require_http_methods(["GET"]).
3. Static analysis found nothing in complete_transfer or the stock rules. It reported no bugs,
   vulnerabilities or hotspots there. My own tests found a logic defect that Sonar did not:
   a JSON boolean cancel flag is treated as a dispatch. Static analysis finds code patterns,
   not wrong business logic.
4. Coverage 36.5% is the whole scanned scope. Coverage of the four transfer functions is
   100% from the team tests. The rest (import/export, serializers, email) is not covered.
5. The default quality gate passed because it checks new code only and this was the first
   analysis. It would not block a pull request with low overall coverage. A custom gate with
   thresholds justified from measured results is needed (CI step).

### Still to add
- Text of the analysis warning (See details)
- Technical debt and complexity values
- Per-file coverage of stock_manager/views.py (Sonar Code tab) compared with coverage report
- Complexity of complete_transfer from SonarQube or radon, compared with hand value 12
| Technical debt | 10 min (email_service 5 min, stock_manager 5 min, ssm 0); debt ratio 0.0%; maintainability rating A |
### Cyclomatic complexity comparison
- Hand calculation (CFG, complete_transfer): N = 22, E = 32, V(G) = 12; decisions + 1 = 12.
- radon (function level, run 2026-11-27): complete_transfer = 12 (grade C). Agrees with hand value.
  Next highest: transfer_to_shop 9, transfer_item 8, submit_transfer_request 4.
- SonarQube (file level only): views.py = 73; project total 240 (stock_manager 213,
  email_service 20, ssm 7). Cognitive complexity total 404.
- SonarQube's 73 is a sum over every function in views.py, so it cannot be compared directly
  with the single-function value 12.
- Difference between tools: to add after checking one small function (index or get_user)
  by hand against radon and SonarQube.
- Conclusion: complete_transfer is the most complex function in views.py, which supports
  choosing it as the critical function for MCC and MC/DC.
## CI quality gate (GitHub Actions, on every pull request to main)
Jobs: tests-and-coverage, mutation, sonarqube. No continue-on-error and no || true.
Thresholds and why:
- Coverage of the four transfer functions: 100% (measured 100%; required by the brief).
- mutmut score on transfer_to_shop: at least 95% (measured 100%, 70/70).
- Custom operators: at least 90% (measured 100%, 10/10).
- SonarQube coverage minimum 30% (measured 36.5% before the extra tests; about 6 points margin).
- SonarQube duplication maximum 5% (measured 2.1%).
Evidence:
- PR #1: first run, mutation job failed on a syntax error in custom_mutants.py (fixed).
- PR #3: fix for issue #2, 2 checks passed.
- PR #4: defect reintroduced on purpose, both checks failed, closed unmerged.
- PR #5: SonarQube job added, 3 checks passed, quality gate PASSED.
Limits: the failing-test commit of PR #3 had no CI run of its own; the red run is PR #4.
Mutmut runs with --max-children 1 because the test settings use one shared SQLite test file.

## Traceability matrix (unit level)
| ID | Requirement | Rule | Tests |
|---|---|---|---|
| FR1 | A shop user can request a quantity of an item, creating a pending record | R1 | test_R1_boundary_request_quantity, test_R1_request_does_not_change_stock |
| FR2 | Quantity must be a whole number from 1 up to warehouse stock | R1 | test_R1_boundary_request_quantity, test_R1_negative_and_non_integer_rejected, test_R1_unknown_sku_404, test_direct_zero_quantity_rejected, test_request_over_stock_exact_message |
| FR3 | A pending request can be changed until it is sent | R3 | test_R3_draft_can_be_amended |
| FR4 | Sending marks it ordered and an ordered request cannot be changed | R3 | test_R3_submit_marks_ordered, test_R3_ordered_cannot_be_amended, test_amend_after_order_exact_message, test_R3_submit_twice_second_rejected, test_R3_submit_with_nothing_pending_rejected |
| FR5 | In maintenance mode shop users cannot request, send or cancel; managers can still dispatch | R2 | test_R2_locked_blocks_shop_user_transfer, test_R2_locked_blocks_submit, test_R2_locked_shop_user_cannot_cancel, test_R2_locked_manager_can_still_dispatch, test_R2_set_lock_only_managers, test_locked_shop_user_cancel_gets_exact_maintenance_message |
| FR6 | Dispatch moves stock to the shop and clears the pending record | R3 | test_R3_dispatch_moves_stock_and_clears_pending, test_R3_dispatch_accumulates_existing_shop_stock, test_dispatch_reduces_only_the_dispatched_item, test_dispatch_keeps_users_other_pending_item |
| FR7 | Dispatch is refused for insufficient stock, repeat dispatch or invalid quantity, with no change | R1, R3 | test_R3_dispatch_over_stock_rejected_nothing_changes, test_R3_dispatch_twice_second_rejected_no_duplicate, test_R3_dispatch_invalid_quantities, test_dispatch_race_guard_rejects_when_stock_vanished |
| FR8 | Cancel removes only the chosen pending record and leaves stock unchanged | R3 | test_R3_manager_cancel_removes_pending_stock_unchanged, test_R3_cancel_with_nothing_pending_rejected, test_cancel_one_item_leaves_users_other_pending_item, test_json_boolean_cancel_is_treated_as_cancel (issue #2) |
| FR9 | Only managers dispatch; shop users cancel only their own transfers | R4 | test_permission_mcc (rows 1-8), test_R4_shop_user_cannot_dispatch, test_R4_shop_user_can_cancel_own, test_R4_shop_user_cannot_cancel_others, test_R4_manager_cannot_request_transfer, test_R4_ungrouped_user_denied, test_R4_anonymous_denied |
The ruleset was first saved without target branches, so it protected nothing. Direct commits 223fde9, 737f902 and 7733f0a (an empty test commit) reached main for that reason.
After adding the default branch as the target, the demonstration was repeated in pull request #__ and the merge was blocked.
Pull request #4 was the earlier demonstration, before enforcement worked.
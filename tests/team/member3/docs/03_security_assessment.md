# Member 3 - Defensive security assessment (brief §4, rubric 6 marks)

Scope: local copy (group baseline `ce90315b`; runs made on the newer upstream commit `f22cf6be`), synthetic data, test accounts only. Methods: source review, normal application actions through Playwright, passive observation. **No attack traffic, no fuzzing, no exploitation of anything beyond the local test instance.**

## 1. Attack surface for the two workflows

| Route | Method | Used by | Data read / changed | Auth rule in source |
|---|---|---|---|---|
| `/accounts/login/` | GET/POST | both | session | Django auth + django-axes lock-out (limit set by `AXES_FAILURE_LIMIT`; the example `.env` uses 3) |
| `/` | GET | both | dashboard HTML | `@login_required` |
| `/auth/user/` , `/api/auth/user/` | GET | both | username, groups | any authenticated |
| `/api/items/` | GET | W1 (stock check), W2 | `Item` (sku, qty, price) | authenticated; writes: managers only |
| `/api/transfer/` | POST | **W1** | creates/updates `TransferItem` | group `shop_users`, maintenance off |
| `/api/submit-transfer-request/` | POST | **W1** | `TransferItem.ordered=True`, sends e-mail | any authenticated, maintenance off |
| `/api/transfer_items/` | GET | W1, W2 | `TransferItem` | managers see all *ordered*; others see own |
| `/api/complete-transfer/` | POST | **W2** (and W1 cancel) | `Item.quantity`, `ShopItem`, deletes `TransferItem` | managers dispatch/cancel; others cancel **own** only |
| `/api/shop_items/` | GET | W2 result | `ShopItem` | own rows only |
| `/api/get_edit_lock_status/`, `/api/set_edit_lock_status/` | GET / POST | both | `Admin.edit_lock` | set: managers only |

Sensitive data: usernames/e-mail, stock quantities and prices, session cookie. No payment data.

## 2. Access matrix and automated role checks

Playwright logs in through the real form for each role, then calls the routes from inside the browser session (cookies + CSRF header). Every row is recorded **by the test** to `evidence/access_checks.csv` (role, action, expected, observed, evidence); the whole file is regenerated on each run. 10 checks, 10 pass.

| ID | Role | Action | Expected | Observed | Evidence (from CSV) |
|---|---|---|---|---|---|
| AC1 | shop user | POST `/api/transfer/` | ALLOW 200 | 200 | TransferItem created |
| AC2 | manager | POST `/api/transfer/` | DENY 403 | 403 | `Permission denied.`; 0 TransferItems |
| AC3 | shop user | POST `/api/complete-transfer/` (dispatch) | DENY 403 | 403 | warehouse qty stays 10 |
| AC4 | manager | POST `/api/complete-transfer/` (dispatch) | ALLOW 200 | 200 | warehouse qty 7 |
| AC5 | shop user | cancel **another shop's** transfer (IDOR) | DENY 403 | 403 | other shop's row still exists |
| AC6 | shop user | POST `/api/set_edit_lock_status/` | DENY 403 | 403 | `edit_lock` still False |
| AC7 | shop user | GET `/api/transfer_items/` with 2 shops' rows | own rows only | only `shop1` | usernames returned = [shop1] |
| AC8 | anonymous | GET `/` and POST `/api/transfer/` | redirect to login / 403 | redirect + 403 | URL `/accounts/login/?next=/` |
| AC9 | shop user | POST without `X-CSRFToken` | DENY 403 | 403 | `CSRF Failed: CSRF token missing.` |
| AC10 | shop user | UI: manager controls visible? | hidden | hidden | screenshot `evidence/shop_user_dashboard.png` (UI hiding is not an access control; AC2-AC6 are the real checks) |

## 3. Security controls reviewed (observation + source corroboration)

**SC-1 Session and CSRF cookies** (`security/test_session_and_headers.py`)
* Observed after login: `sessionid` is `HttpOnly`, `SameSite=Lax`; `csrftoken` is JS-readable by design (the page's jQuery reads it for the `X-CSRFToken` header).
* Source: `ssm/settings.py` sets `SESSION_COOKIE_HTTPONLY=True` and, whenever `DEBUG` is off, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_SSL_REDIRECT` and HSTS (1 year). A test reloads the base settings with `DEBUG=False` and asserts all of that. (The live test server runs over plain HTTP, so `Secure` is intentionally off *there* - stated so nobody reads it as a defect.)
* Verdict: **control verified, no finding.**

**SC-2 Role checks and CSRF enforcement** - AC1-AC9 above. DRF `SessionAuthentication` enforces CSRF on every state-changing call (AC9). **Verified, with the logic gaps in section 4.**

**SC-3 Response headers** - observed `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and a `Content-Security-Policy` containing `object-src 'none'`, `frame-ancestors 'none'`, `connect-src 'self'` (source: `ssm/middleware.py`). Weakness SEC-02: the CSP allows `'unsafe-inline'` scripts (documented in settings; needed by inline handlers), so it does not stop inline-script XSS on its own. Low; the code escapes output.

**SC-4 Brute-force protection** - django-axes is configured (`AXES_FAILURE_LIMIT`); disabled in the test settings, covered by upstream tests. Not re-tested by this member.

## 4. Findings (each linked to the risk register - fill the R-numbers from the shared register)

Reproduced by `security/test_api_findings.py` and the E4 browser test; each test is `xfail(strict=True)`, so CI stays green **and** turns red the moment a fix lands (prompting removal of the marker).

| ID | Component | Evidence | Likely impact | Sev. (L x I) | Recommended correction |
|---|---|---|---|---|---|
| **M3-F01** ([#15](https://github.com/Asifa-Minahil011/simple-stock-management/issues/15)) | `views.complete_transfer` -> `transfer_to_shop(complete=True)` | Dispatching with **no pending request** changes stock (10 -> 7, shop +3). Replaying a dispatch decrements again: stock 10 -> 2 after one request for 4, dispatched twice (UC2-E4). | Stock records corrupted by a stale screen, double click or two managers; a manager can move stock with no request. **Integrity / business-logic.** | **High** (3 x 4 = 12) | In the dispatch transaction fetch the `TransferItem` with `select_for_update()`, require it to exist and `ordered=True`, use *its* quantity (or reject larger), delete it in the same transaction; return 404/409 otherwise. |
| **M3-F02** ([#16](https://github.com/Asifa-Minahil011/simple-stock-management/issues/16)) | `views.complete_transfer` | A shop user POSTs `cancel=true` for their **own already-sent** request and it succeeds (UI disables the button; API does not). Breaks rule BR4 / README "can no longer be amended". | Shop user can withdraw a request the warehouse is already preparing. **Broken state rule.** | Medium (2 x 3 = 6) | In the non-manager branch reject cancel when `ordered=True` (403/400). |
| **M3-F03** ([#17](https://github.com/Asifa-Minahil011/simple-stock-management/issues/17)) | `views.transfer_item` | `Item.objects.get(sku=...)` ignores `is_active`: a soft-deleted item can still be requested (200). | Requests for items the manager removed. | Low (2 x 2 = 4) | `Item.objects.get(sku=sku, is_active=True)` -> 404. |
| **M3-F04** ([#18](https://github.com/Asifa-Minahil011/simple-stock-management/issues/18)) | `views.complete_transfer` / `transfer_to_shop(cancel=True)` | Cancelling a missing transfer raises `DoesNotExist`, answered as generic "unexpected error" (400) and logged as ERROR with a stack trace. | Misleading message, noisy logs; no data impact. | Low (2 x 1 = 2) | Catch `TransferItem.DoesNotExist` -> 404. |
| SEC-02 | CSP in `ssm/settings.py` | `script-src ... 'unsafe-inline'` | Weakens XSS defence-in-depth. | Low | Move inline handlers to a script file and use nonces. |
| SEC-03 | `Pipfile` | All dependencies unpinned and **no lock file in the repo**. | Builds not reproducible; a vulnerable version can be pulled silently. | Low | Commit `Pipfile.lock` or pinned requirements. |
| SEC-04 ([#19](https://github.com/Asifa-Minahil011/simple-stock-management/issues/19)) | `templates/index.html` lines 9-10, `templates/registration/login.html` | jQuery and Bootstrap are loaded from CDNs (`code.jquery.com`, `cdn.jsdelivr.net`) with no `integrity` attribute; ZAP: Sub Resource Integrity missing (x5), Cross-Domain JavaScript inclusion (x1). | A compromised CDN would run attacker code inside the logged-in dashboard; the CSP explicitly allows `code.jquery.com`. Risk register: R-__ | Low (2 x 3 = 6) | Add `integrity` + `crossorigin` to each tag, or serve the files from the app. |

Also noted (no test, observation only): `transfer_item` checks maintenance mode *before* the role, so a non-shop user hitting `/api/transfer/` during maintenance sees the maintenance message instead of "Permission denied".

## 5. Dependency audit

`pip-audit 2.10.1` against the **13 installed packages** the app uses (list and exact versions in `evidence/security/requirements-audited.txt`: Django 6.1.3, djangorestframework 3.18.3, django-axes 9.1.0, django-ipware 8.0.0, django-anymail 15.3, gunicorn 27.0.1, gevent 26.9.0, openpyxl 3.1.5, pandas 3.0.5, natsort 8.4.0, pytz 2026.6, python-dotenv 1.2.3, dotenv 0.9.9). Raw output: `evidence/security/pip_audit.json`.
Result: **No known vulnerabilities found.** Documented as a verified control. Caveat: the audit covers the versions installed on the day (Pipfile does not pin - see SEC-03).

## 6. OWASP ZAP passive scan (executed)

ZAP 2.17.0, passive only, with the Playwright suite driven through its proxy (use cases, usability, access matrix: 32 tests, 31 passed and 1 expected failure). Raw output: `evidence/security/zap/zap_alerts.json` and `zap_report.html`.

| ZAP alert | Risk | My assessment | Action |
|---|---|---|---|
| CSP: script-src / style-src `unsafe-inline` | Medium | Real. Same as SEC-02: inline handlers force `unsafe-inline` in `ssm/settings.py`. Defence in depth only; the app relies on output escaping. | Move inline handlers to a file and use nonces |
| Sub Resource Integrity missing; Cross-domain JS inclusion | Low | **New finding SEC-04.** jQuery and Bootstrap load from CDNs without `integrity` (`templates/index.html` lines 9-10, `login.html`). A CDN compromise runs code in the dashboard. | Add `integrity` + `crossorigin`, or self-host |
| Cookie No HttpOnly | Low | By design: only `csrftoken`, which the page's JavaScript reads. `sessionid` was not flagged, which agrees with check SC-1. No finding. | None |
| Sensitive information in URL | Info | The page sends `shop_user_username=shop1`; the server ignores it and filters by session (check AC7). A username is not a secret. | Remove the unused parameter |
| Server version header | Low | Test-environment artifact (Django's development server). Not checked on gunicorn. | Check the header behind the real server/proxy |
| Suspicious comments | Info | False positive. Two ordinary developer comments in the dashboard's inline script (`templates/index.html`) matched ZAP's keyword list ("user", "from"). I read them: they describe code behaviour and contain no credentials, internal paths or secrets. | None |
| Authentication request / session management / modern web app | Info | ZAP notes only, not vulnerabilities. | None |

One HTTP 500 on `/api/set_edit_lock_status/` was seen once in a first run that used the tool settings. It did not reproduce in the clean run and is not counted as a finding.

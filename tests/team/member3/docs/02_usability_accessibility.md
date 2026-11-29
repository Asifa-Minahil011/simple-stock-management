# Member 3 - Usability and accessibility evaluation (brief §3, rubric 5 marks)

All checks are automated; no participants. Tools: Playwright (Python) for tasks, `@axe-core/playwright` for the axe-core scan, Lighthouse (accessibility, best practices, SEO) for the second tool.
Group baseline `ce90315b`; my runs were made on the newer upstream commit `f22cf6be`. Page assets (jQuery, Bootstrap) are served from local copies of the exact CDN versions so the scan works offline and uses the **real** Bootstrap CSS.

## 1. Automated task tests (`e2e/test_usability.py`)

| Test | Workflow | What it does | Result |
|---|---|---|---|
| **UT-1** | W1 | Opens the dashboard as a shop user. Submits **6 units when 5 are in stock** (rejected), checks the error text names the problem (stock), then navigates **by keyboard only**, types the corrected value 5, tabs to *Send Transfer Request* and submits with **Enter**. | PASS |
| **UT-2** | W2 | Manager opens *Transfers Pending*, clicks *Dispatch* (located by accessible role/name), asserts line gone, warehouse quantity updated, no alert, DB postconditions. | PASS |

Keyboard assertions in UT-1: the focus order read from `document.activeElement` equals `#searchBox1 -> #refreshWarehouse -> each "Transfer Qnt" field in DOM order`; Shift+Tab moves backwards; after the quantity is entered the next Tabs reach `#searchBox3 -> #refreshTransfersPending -> #submitTransferRequest`; Enter on the button sends the request (`ordered=True` in the DB).

### Usability findings from the task tests

| ID | Observation (evidence) | User impact | Proposed fix |
|---|---|---|---|
| UX-01 | Rejection text is "Not enough stock to transfer" (UT-1). It does not say how many units are available. | User must guess the corrected value. | "Only 5 in stock - enter 5 or less." |
| UX-02 | Dispatch gives no success message; success is only inferred from the row vanishing (UT-2, `dialogs == []`). | Manager may doubt the click worked. | Show a status message "Dispatched 4 x SKU-1 to shop1" in an `aria-live` region. |
| UX-03 | Entering **0** does nothing visible; the app only writes `Enter more than 0!` to the browser console (UC1-E5). | Silent failure. | Show an inline message next to the field. |
| UX-04 | Every error is a blocking `alert()` (all `dialogs` assertions). | Interrupts work, cannot be styled/linked to the field. | Inline `role="alert"` message beside the field. |

## 2. Lighthouse + axe-core results

Key screens (one per role/use-case): `login` (entry to both), `shop-dashboard` (UC-1), `mgr-dashboard` (UC-2). Raw JSON for every scan: `evidence/a11y/{before,after}/`. Issues found by both tools are **counted once** (`a11y/consolidate.py`). Full per-issue tables with element, user impact and proposed fix: `evidence/a11y/issues_before.md` and `issues_after.md`.

### Before (baseline)

| Screen | Lighthouse a11y | Best practices | SEO | Distinct issues |
|---|---|---|---|---|
| login | 91 | 96 | 90 | 6 |
| shop-dashboard | 100 | 100 | 91 | 5 |
| mgr-dashboard | 96 | 100 | 91 | 6 |
| **Total** | | | | **17** |

Highest-priority issues (impact from axe-core):

1. **`label` - critical** (found by both tools). *Login:* the `<label for="username">` points at an id that does not exist, so both inputs have no accessible name. *Manager dashboard:* 20 inputs (maintenance toggle, editable price/quantity/description fields, transfer quantity fields) have no label. Fix: add matching `id`/`for` or `aria-label`.
2. `landmark-one-main`, `region`, `page-has-heading-one` (moderate, axe only) on every screen: no `<main>`, no `<h1>`, content outside landmarks.
3. `landmark-unique` (moderate): identical `aria-label="Page navigation"` on three pagination controls.
4. `meta-description`, `errors-in-console` (Lighthouse only, low): no meta description; `/favicon.ico` returns 404.

### Fix applied - login screen (`templates/registration/login.html`)

`id` on both inputs (+ `autocomplete`), whole form inside `<main>`, `<h2>` -> `<h1>`, `<meta name="description">`, and a **visible `role="alert"` error message** when a login fails (the baseline template showed no error at all). Regression tests that **fail on the baseline template and pass after the fix**: `e2e/test_login_screen_fix.py` (verified both ways).

### After

| Screen | Lighthouse a11y | Best practices | SEO | Distinct issues |
|---|---|---|---|---|
| **login** | **91 -> 100** | 96 -> 96 | **90 -> 100** | **6 -> 1** (only the favicon 404 remains) |
| shop-dashboard (unchanged control) | 100 -> 100 | 100 -> 100 | 91 -> 91 | 5 -> 5 |
| mgr-dashboard (unchanged control) | 96 -> 96 | 100 -> 100 | 91 -> 91 | 6 -> 6 |
| **Total** | | | | **17 -> 12** |

axe-core on the login screen: 4 violation rules (7 nodes) -> **0 violations**. The two dashboards were not touched and serve as a control: their numbers are identical before and after, which shows the improvement comes from the fix and not from run-to-run noise.

### Method notes / limits (be ready to state these in the viva)
* Lighthouse is run **inside the same logged-in browser tab** (Puppeteer page). An earlier attempt opened a fresh tab and silently audited the login redirect for the dashboards; the script now **aborts if the audited URL differs from the requested one**.
* Axe and Lighthouse use different axe-core versions, so counts can differ slightly (e.g. the transfer inputs, which only have a `placeholder`, pass both tools, but a placeholder is a weak label).
* Automated tools find only a fraction of WCAG problems; axe reported no colour-contrast violations (some elements are listed as "needs review" in its `incomplete` results and were not manually checked), and keyboard order and the `alert()` pattern (UX-04) were checked by the Playwright tests.

# Static analysis: SonarQube and cyclomatic complexity

Tool: SonarQube Community Build v26.11 (MQR mode), local Docker, first scan on 2026-11-27.
Scope: stock_manager, ssm, email_service (migrations and static files excluded). About 1.7k lines of code.
Analysis warnings: (read "See details" in SonarQube and write what it says here)

## Metrics and what each one says
| Metric | Value | What it shows about quality and risk |
|---|---|---|
| Cyclomatic complexity | 240 in total (stock_manager 213, email_service 20, ssm 7); views.py 73 | Counts independent paths. Each path needs a test to be covered, so more paths mean more test effort and more chances of a missed case. 89% of it sits in stock_manager, where the transfer rules are, so that is where the testing effort goes. |
| Cognitive complexity | 404 | Measures how hard the code is to read, penalising nested conditions. It is higher than the cyclomatic figure, which suggests nesting. Harder-to-read rule code is more likely to be changed wrongly. |
| Duplications | 2.1% | Low. Copy-pasted code would force a fix to be made in several places; at 2.1% that risk is small. |
| Maintainability issues (code smells) | 2, rating A | Both come from one rule: the pytz library is outdated for Python 3.9 and later. Low effort to fix. |
| Technical debt | 10 min, debt ratio 0.0%, rating A | The estimated time to fix all maintainability issues is tiny: 5 minutes each in email_service and stock_manager. It only counts what the rules detect. |
| Reliability issues (bugs) | 2, rating C | The same two pytz findings counted against reliability: pytz can handle daylight saving incorrectly. They are in the e-mail and spreadsheet code, not in the transfer rules. |
| Security issues (vulnerabilities) | 3, rating B | The two pytz findings (low) plus one low finding: the index page view does not restrict its HTTP methods. |
| Security hotspots | 0, rating A | Nothing needs manual security review. SonarQube marks this metric as deprecated. |
| Coverage | 36.5% on the first scan (team tests only, whole scope) | About a third of the executable code ran in the tests. The first scan came before the extra tests; the figure rose afterwards (re-scan: ____). A low overall figure means defects in untested modules would not be caught. |
| Quality gate | Passed (default gate) | The default gate judges new code only. The first scan had no baseline, so it passed even with 36.5% coverage. It would not stop a weak pull request, which is why the pipeline uses its own gate (coverage at least 30%, duplications at most 5%). |

## Findings
3 distinct findings; MQR mode counts one finding against several qualities, so the counts above add up to 7.
| # | File, line | Rule | Is it real? | Fix |
|---|---|---|---|---|
| 1 | email_service/email.py L16 | do not use pytz with Python 3.9+ | real but low risk here | replace pytz with zoneinfo |
| 2 | stock_manager/utils.py L12 | same | real but low risk here | same |
| 3 | stock_manager/views.py L241 (index) | specify the HTTP methods | real, low | add require_http_methods(["GET"]) |
(Check how pytz is used in both files before you decide the real risk.)

## What static analysis did not find
It reported no bug in complete_transfer or the stock rules. My own tests found a logic defect it missed (issue #2: a JSON boolean cancel flag is treated as a dispatch), and they found that dispatch does not check for a pending request (see the business rules notes). Static analysis recognises code patterns, not wrong business logic.

## Cyclomatic complexity: hand calculation against tools
- Function: complete_transfer. CFG: docs/cfg_complete_transfer.png, 22 nodes and 32 edges.
- Hand: V(G) = E - N + 2 = 32 - 22 + 2 = 12. Check: decisions + 1 = 11 + 1 = 12.
- radon (function level): 12, rank C. Agrees with the hand value.
- SonarQube: reports per file only, so it cannot be compared with one function. views.py = 73.
- Small-function check: get_user has one if, so V(G) = 1 + 1 = 2. radon reports 2.
- Why the file totals differ between tools: ____ (write only what you have verified).
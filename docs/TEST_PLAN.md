# Test plan: Simple Stock Management, stock transfer module

Owner of this section: Member 1 (code quality and CI). Shared sections are agreed with the group.

## 1. Scope
System: Simple Stock Management (Django REST Framework, jQuery front end, SQLite).
Upstream: https://github.com/ConsciousUniverse/simple-stock-management, commit ce90315b6e243103487465fb2b26ac91de55e7a7, GPLv3.
Module: stock transfer.
- Workflow A: a shop user requests stock, changes or sends the request, or cancels it.
- Workflow B: a manager dispatches the request (stock moves from warehouse to shop) or cancels it.
Shared record: the warehouse quantity of an item (read by A, changed by B).
In scope: the four business rules R1 to R4 and the nine requirements FR1 to FR9 (see REPORT_NOTES.md).
Out of scope: item catalogue management, spreadsheet import and export, e-mail delivery.
Justification: the brief asks for two related workflows in one module.

## 2. Approach by risk level
| Risk level | Area | Technique and depth |
|---|---|---|
| High | R4 permissions, R3 stock movement on dispatch | MCC and MC/DC, boundary and decision tests, mutation testing, security role checks |
| High | R1 quantity limit | boundary tests (below, at, above), equivalence classes, mutation |
| Medium | R2 maintenance mode | decision table (2 conditions), state tests |
| Medium | R3 state changes | state transition tests (allowed and disallowed) |
| Low | read-back lists, configuration getters | example-based tests |
The full product and project risk register is owned by Member 2 and is linked to this plan.

## 3. Roles
- Member 1: static analysis, white-box unit tests, mutation, CI gate, test plan and estimates, traceability.
- Member 2: API tests, test data generation, risk register, exit criteria, defect log.
- Member 3: use cases, usability, accessibility, security, performance, progress reports.

## 4. Environment
- Windows 11 with VS Code (editing), WSL Ubuntu 24 (mutation testing), Docker Desktop (SonarQube).
- Python 3.13 (Windows), Python 3.12 (WSL and CI), Django, DRF, SQLite.
- Tools: pytest, pytest-django, coverage.py, mutmut 3.8.1, a custom AST mutation script, radon, SonarQube Community Build v26.11, GitHub Actions on ubuntu-latest.

## 5. Test data
Synthetic only. scripts/reset_and_seed.py recreates the database with users manager, shop1 and shop2 and three items. Automated tests create their own records and use a file-backed test database that is created and removed by the test runner.

## 6. Schedule
| Period | Work |
|---|---|
| (week) | baseline, business rules, requirements |
| (week) | unit tests, CFG, SonarQube |
| (week) | mutation testing, CI gate, fix and blocked pull requests |
| (week) | report, evidence, viva practice |
Fill in the real dates.

## 7. Entry, exit, suspension and resumption criteria
Entry: baseline pinned, application runs locally, reset script works, tests run in CI.
Exit criteria (measurable):
1. Coverage of the four rule functions is 100% of statements and branches (scripts/check_coverage.py). Tied to the R3 and R4 risks.
2. mutmut score on transfer_to_shop is at least 95% and the custom-operator score at least 90%. Tied to the stock-movement risk.
3. No open defect of critical or major severity; fixes are merged through a pull request with a passing pipeline.
4. The SonarQube quality gate passes on the main branch.
Suspension: the pipeline is red on main, or the seed script fails. Resumption: fixed and green again.

## 8. Risks to the plan
Teammates' areas depend on the same repository; time before the deadline; mutmut runs only on Linux; CI changes cannot be tested locally.

## 9. Three-point estimate (hours)
Expected = (optimistic + 4 x likely + pessimistic) / 6. Estimates were made (state honestly when): ____
| Area | Optimistic | Likely | Pessimistic | Expected | Actual |
|---|---|---|---|---|---|
| Baseline and setup |  |  |  |  |  |
| SonarQube and complexity |  |  |  |  |  |
| Unit tests, MCC and MC/DC |  |  |  |  |  |
| Mutation testing |  |  |  |  |  |
| CI pipeline and gate |  |  |  |  |  |
| Test plan, traceability, report |  |  |  |  |  |
Comparison and reasons for the differences: ____
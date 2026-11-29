# Member 3 - user-facing quality (use cases, usability, accessibility, security, performance)

Upstream: https://github.com/ConsciousUniverse/simple-stock-management - group baseline commit `ce90315b6e243103487465fb2b26ac91de55e7a7` (my runs were made on the newer upstream commit `f22cf6beccf46cc110cac33a2b59a595ec23f037`) (GPLv3).
Everything here lives under `tests/team/member3/`; no upstream test was modified. The only change outside this folder is the accessibility fix to `templates/registration/login.html` (put it on its own branch / PR).

## Setup (Python 3.12, Node 20+)
```bash
pip install django djangorestframework python-dotenv gunicorn gevent "django-axes[ipware]" django-anymail openpyxl pytz pandas natsort \
            pytest pytest-django pytest-playwright pytest-html pip-audit requests
playwright install chromium
cd tests/team/member3/a11y && npm install && cd -          # axe-core + Lighthouse
```
(The repo has migrations git-ignored; tests create tables themselves, tool runs use `migrate --run-syncdb` inside `seed.py`.)

## Run the automated tests
```bash
python -m pytest tests/team/member3 -q                       # 36 passed, 6 xfailed (documented defects)
python -m pytest tests/team/member3 --html=tests/team/member3/evidence/member3_playwright_report.html --self-contained-html
```
| Folder | Content |
|---|---|
| `e2e/` | UC-1 and UC-2 (every flow), 2 usability tests incl. keyboard navigation, login-fix regression tests |
| `security/` | access matrix (10 role checks -> `evidence/access_checks.csv`), cookie/header controls, API weakness tests (xfail strict) |
| `perf/` | `test_failure_recovery.py` (2 tests), k6 script, runner, summariser, smoke check |
| `a11y/` | `scan.mjs` (axe + Lighthouse), `consolidate.py` (de-duplicate, before/after) |
| `tools/` | `seed.py` (reset to identical synthetic data), offline-asset middleware for tool runs |
| `vendor/` | local copies of jQuery 3.7.1 and Bootstrap 5.3.0 / 5.3.8 (what the templates load from CDNs) |
| `docs/` | use cases, usability/a11y report, security assessment, performance/recovery, AI-use record |
| `evidence/` | generated output (reports, CSV, JSON, screenshot) |

## Tool runs (accessibility scan, k6, ZAP)
```bash
export DJANGO_SETTINGS_MODULE=tests.team.member3.settings_m3 M3_DB=/tmp/m3.sqlite3
python tests/team/member3/tools/seed.py                       # reset: manager, shop1..20, perf1..20, SKU-1..5, PERF-1
python -m gunicorn ssm.wsgi:application --bind 127.0.0.1:8765 --workers 2 --threads 4 &
cd tests/team/member3/a11y && node scan.mjs before            # (set CHROME_PATH=... if Playwright's Chromium is elsewhere)
python consolidate.py
bash tests/team/member3/perf/run_perf.sh                      # needs k6      -> evidence/perf/
bash tests/team/member3/security/run_zap_passive.sh           # needs Docker  -> evidence/security/zap/
pip-audit -r tests/team/member3/evidence/security/requirements-audited.txt --no-deps --disable-pip
```
Accounts for every tool run: `manager`, `shop1`..`shop20`, `perf1`..`perf20`, all with password `test-pass-123` (synthetic, local only).

## Status of the evidence
| Item | State |
|---|---|
| Use-case + usability + security + recovery tests | **Executed**, results in `evidence/` |
| Lighthouse + axe before/after, pip-audit | **Executed**, raw JSON in `evidence/` |
| k6 runs | **Not executed** (k6 could not be run where this was authored) - script and runner are ready |
| OWASP ZAP passive scan | **Not executed** (no Docker there) - script ready |
| Weekly GQM reports, test completion report, final PDF | Not part of this folder (shared / assembled by you) |

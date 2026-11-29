# AI-use record - Member 3

Tool used throughout: Claude (Anthropic), agentic coding session. The full chat transcript is kept and exported with the submission (these are my prompts).

| # | Purpose | Output (files) | What I checked or changed myself |
|---|---|---|---|
| 1 | Read the brief and repo; probe the API for rule violations | Findings M3-F01..F04 | The probes are strict xfail tests; I ran them and they fail for the stated reason. I checked E4 with `--runxfail` (it fails on "stock must be reduced exactly once"). I filed GitHub issues #15-#19. [CONFIRM: I read the code paths in `views.py` for each finding] |
| 2 | Use-case specs and Playwright tests | `docs/01_use_cases.md`, `e2e/test_uc*.py`, `e2e/helpers.py`, `conftest.py` | I ran the suite on my machine (Member 3: 36 passed, 6 xfailed). [CONFIRM: I read each test and can explain it; I compared BR1-BR4 with the group's rules] |
| 3 | Usability and keyboard tests | `e2e/test_usability.py` | One test was flaky (2 passes, then 2 failures in a loop of 4). I diagnosed a race with the app's table reload, added an explicit wait, and re-ran it 10 times (10/10 passed). |
| 4 | Access matrix, cookie/header and API-weakness tests | `security/*` | I ran them and the OWASP ZAP passive scan myself in Docker, then triaged each alert. One first ZAP run was invalid (an exported `DJANGO_SETTINGS_MODULE` overrode the settings); I unset it and re-ran. An HTTP 500 seen once did not reproduce, so the report states it without a claimed cause. |
| 5 | axe/Lighthouse scan, consolidation, login-page fix | `a11y/*`, `templates/registration/login.html`, `e2e/test_login_screen_fix.py` | I checked the before/after comparison table against my own output (login a11y 91 to 100, SEO 90 to 100; dashboards unchanged as the control). [CONFIRM: I opened the login page before/after and understand each fixed issue] |
| 6 | Failure-recovery tests, k6 script and runner, ZAP script | `perf/*`, `security/run_zap_passive.sh` | I installed k6 and ran it myself. My first k6 result was invalid (cookies reset every iteration, wrong iteration counter), so the script was fixed and re-run; the figures in doc 04 are from the valid runs (0% failures, p95 under 27 ms). [CONFIRM: I can explain REC-1 and REC-2] |
| 7 | Draft reports | `docs/02..04` | I edited doc 03 (added SEC-04, the full ZAP alert table, removed a stale heading) and filled doc 04 section 3 with my real k6 numbers. [CONFIRM: I checked every number in docs 02-04 against `evidence/`] |
| 8 | Git, PR and CI help | PR #14, `.github/workflows/quality-gate.yml`, `conftest.py` | I rebased only my commits onto the group's main. The first CI run failed on all three checks because Playwright was not installed. I added `pytest-playwright` and a Chromium step to the two jobs that run the whole suite, and made my browser tests skip themselves when Playwright is missing (the mutation job). I tested both situations locally; all three checks then passed. |

## Mistakes caught during the work
- A first Lighthouse attempt audited the login redirect instead of the dashboards; the script now aborts on a URL mismatch.
- An offline-assets helper wrote a wrong `Content-Length` and hung the browser; fixed.
- A blind `sed` corrupted `docs/04_performance_recovery.md`; I rebuilt it with a script and verified with grep.
- Personal study notes were committed once by mistake; I removed them before pushing. They are not part of the submission.
- The first pull request pointed at the upstream open-source repository instead of the group's fork; I noticed it before creating the PR and changed the base.

Anything I cannot explain in the viva is not claimed as my work.

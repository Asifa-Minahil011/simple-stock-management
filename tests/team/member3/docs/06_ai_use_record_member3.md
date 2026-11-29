# AI-use record - Member 3 (draft to verify and complete)

The brief requires: tool, purpose, output, what you checked or changed, and that you keep your prompts. This draft states what the AI tool actually produced; **the "checked / changed by me" column is yours to complete truthfully after you have read, run and understood each item.** Do not submit entries you have not done. Anything you cannot explain in the viva counts as not your work.

| # | Tool | Purpose | Output (files) | Checked / changed by me (fill in) |
|---|---|---|---|---|
| 1 | Claude (Anthropic), agentic coding session | Read the brief and repo; probe the API for rule violations | Findings M3-F01..F04 | Re-run the probes yourself; confirm each against `views.py` |
| 2 | Claude | Write use-case specs and Playwright tests | `docs/01_use_cases.md`, `e2e/test_uc*.py`, `e2e/helpers.py`, `conftest.py` | |
| 3 | Claude | Write usability + keyboard tests | `e2e/test_usability.py` | |
| 4 | Claude | Write access matrix, cookie/header and API-weakness tests | `security/*` | |
| 5 | Claude | Write axe/Lighthouse scan, consolidation, login fix | `a11y/*`, `templates/registration/login.html`, `e2e/test_login_screen_fix.py` | |
| 6 | Claude | Write failure-recovery tests, k6 script and runner, ZAP script | `perf/*`, `security/run_zap_passive.sh` | Run k6 and ZAP yourself; paste only your own output |
| 7 | Claude | Draft reports and viva notes | `docs/02..04` | Rewrite in your words; check every number against `evidence/` |

Corrections made during the AI session (worth mentioning in the viva): a first Lighthouse attempt audited the login redirect instead of the dashboards and was caught by a sanity check, so the script now aborts on a URL mismatch; an offline-assets helper wrote a wrong `Content-Length` and was fixed.

Prompts: keep the full chat transcript (export it) with the submission.

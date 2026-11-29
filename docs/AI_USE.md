# AI-use record: Member 1

Tool: Claude (Anthropic), chat interface, used from 2026-11 (dates: ____ to ____).
I used it as a guide for setup, to draft code and documents, and to explain errors. Every output was checked as shown below. Prompts are kept in docs/ai_prompts/ (copied from the chat).

| # | Activity | Purpose | What the AI produced | What I checked or changed |
|---|---|---|---|---|
| 1 | Environment setup (Windows, WSL, Docker, venv) | get the project running | step-by-step commands | ran every command; fixed the log-file path in .env; found Pipfile needs 3.13 but WSL has 3.12, so used a venv |
| 2 | Finding business logic | choose the critical function | list of functions and a pick (complete_transfer) | read views.py myself; confirmed the function has the most decisions (radon 12) |
| 3 | Business rules R1 to R4, requirements FR1 to FR9 | test basis | draft wording and tables | checked each rule against the code and README; (changes: ____) |
| 4 | CFG of complete_transfer | hand-calculated complexity | a reference diagram and a Mermaid script | redrew it in draw.io, counted 22 nodes and 32 edges myself, computed V(G) = 12 and checked decisions + 1 |
| 5 | Unit tests in tests/team (rules, internals, MCC, read-back, models) | 100% statement and branch coverage of the rule functions | drafted test files | ran them locally and in CI; read each test; measured coverage with coverage.py; (changes: ____) |
| 6 | MCC table and MC/DC pairs | white-box technique | the 8-row table and the pairs | checked all 8 rows against lines 429 to 443 of views.py |
| 7 | Defect found: JSON boolean cancel flag | defect log and fix PR | the failing test and a one-line fix | reproduced it, logged issue #2, checked the test fails before and passes after |
| 8 | SonarQube setup and analysis text | static analysis | commands and a draft analysis | ran the scanner; read the metrics and issues myself; found 3 distinct findings (the AI first called them 7 issues); rewrote the analysis in my words |
| 9 | mutmut configuration, survivor table, new tests | mutation testing | settings, table and killing tests | ran mutmut; saw false "70 killed" results caused by parallel runs and fixed with --max-children 1; compared my survivor list with the table |
| 10 | Custom mutation script | 5 custom operators | scripts/custom_mutants.py | ran it; understand each operator; fixed a syntax error found by CI |
| 11 | CI workflow and gate scripts | pull-request pipeline | quality-gate.yml, check_coverage.py, check_mutation.py, sonar_ci.py | ran the scripts locally; ran the pipeline on GitHub; checked the thresholds against my measurements |
| 12 | Test plan, traceability, notes | test management | drafts | filled in my own hours and dates; rewrote in my words |

## Mistakes or weak points in the AI output that I caught
- It first reported 7 SonarQube issues; the list showed 3 distinct findings (quality impacts are counted separately).
- A mutation run showed 70 killed and 0 survived; the cause was parallel runs sharing one test database, not strong tests.
- A pull request was opened against the upstream repository by default; I closed it and opened it in my own fork.
- (add anything else you noticed: ____)

## Things I did without AI
- (list, for example: drawing the CFG, running the tools, writing the commit messages, choosing severity and priority for issue #2)

## Confirmation
All prompts are saved. I can explain every file listed above.
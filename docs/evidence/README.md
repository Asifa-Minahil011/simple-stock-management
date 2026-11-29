# Evidence index (Member 1)

Dates: see the git history, for example: git log --format="%ad %s" --date=short -- docs/evidence

| File | What it shows |
|---|---|
| 2026-11-27_team_tests_45pass_1fail.png | First run of the team tests: 45 passed, 1 failed (the cancel-flag defect, issue #2) |
| 2026-11-27_radon_views.png | radon output for stock_manager/views.py: complete_transfer = 12 |
| technical_debt.png | SonarQube technical debt page: 10 min, split by folder |
| survivors_before.txt | The 21 surviving mutants of the first mutmut run |
| survivors_before_diffs.txt | The code change made by each surviving mutant |
| custom_mutants_before.md | Report of the custom mutation script before the two extra tests |
| custom_mutants_report.md | Latest report of the custom mutation script |
| ../cfg_complete_transfer.png | Control flow graph of complete_transfer (22 nodes, 32 edges, V(G) = 12) |

## Evidence not captured yet
The pull request pages, the ruleset, the SonarQube summary and measures, the CI quality gate log,
issue #2, the mutmut before and after counts, and the 100% coverage gate output.
They will be added only if captured from the real pages, with their own dates.
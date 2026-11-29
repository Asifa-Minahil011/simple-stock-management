"""
Security-check recorder: every access decision is written to
tests/team/member3/evidence/access_checks.csv (role, action, expected,
observed, evidence) by the tests themselves - nothing is typed in by hand.
"""
import csv
from pathlib import Path

import pytest

EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"
_rows = []


@pytest.fixture
def record():
    def _record(check_id, role, action, expected, observed, evidence):
        _rows.append(
            dict(check_id=check_id, role=role, action=action, expected=expected,
                 observed=observed, evidence=evidence, result="PASS" if expected == observed else "FAIL")
        )
    return _record


def pytest_sessionfinish(session, exitstatus):
    if not _rows:
        return
    EVIDENCE.mkdir(exist_ok=True)
    with open(EVIDENCE / "access_checks.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(_rows[0].keys()))
        w.writeheader()
        w.writerows(sorted(_rows, key=lambda r: r["check_id"]))

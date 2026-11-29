"""
No-k6 sanity check of the exact HTTP sequence the k6 script performs (GET login page ->
POST credentials with CSRF token -> POST /api/transfer/ with X-CSRFToken). Run against a
seeded, running server to prove the workload is valid BEFORE spending 5 minutes on k6.
This is NOT a performance measurement.
    python tests/team/member3/perf/smoke_check.py http://127.0.0.1:8765
"""
import sys
import time

import requests

base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"
s = requests.Session()
page = s.get(f"{base}/accounts/login/")
r = s.post(f"{base}/accounts/login/", data={"username": "perf1", "password": "test-pass-123",
           "csrfmiddlewaretoken": s.cookies["csrftoken"]}, allow_redirects=False)
assert r.status_code == 302, f"login -> {r.status_code}"
lat = []
for i in range(20):
    t = time.perf_counter()
    r = s.post(f"{base}/api/transfer/", json={"sku": "PERF-1", "transfer_quantity": 1 + i % 5},
               headers={"X-CSRFToken": s.cookies["csrftoken"], "Referer": base + "/"})
    lat.append((time.perf_counter() - t) * 1000)
    assert r.status_code == 200 and r.json()["detail"] == "Transfer successful.", (r.status_code, r.text)
print(f"OK: login 302, 20 x POST /api/transfer/ -> 200 'Transfer successful.'  (max {max(lat):.0f} ms; smoke only)")

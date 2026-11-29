# Member 3 - Performance and recovery (brief §5, rubric 5 marks)

## 1. Operation and limits (set BEFORE testing)

Operation: **`POST /api/transfer/`** - a shop user requests units of a SKU (W1, the step every request starts with). It is state-changing (writes a `TransferItem`) and idempotent per (user, SKU), so a 60 s run keeps the data size constant and runs are comparable.

| Limit | Value | Why it suits this operation |
|---|---|---|
| Response time | **p95 <= 500 ms** | The request fires when a field loses focus and the pending table refreshes right after; a user perceives <0.5 s as "instant". One DB read (item) + one upsert on SQLite should be far below this, so 500 ms leaves headroom for 5 concurrent writers queuing on SQLite's single write lock. |
| Unexpected failures | **< 1 %** | Any response other than HTTP 200 with `Transfer successful.` counts (a 5xx, a 403 from throttling, a 400 'unexpected error'). A stock request that fails 1 time in 100 is already visible to a busy shop. |

Workloads: **1 simulated user** (baseline) and **5 simultaneous users** (each a distinct seeded shop user, `perf1..perf20`). Each workload: **two runs**, 10 s warm-up + **60 s measured window** that starts after all VUs are running; same build, same machine, database re-seeded to identical data before each run.

## 2. How to run (k6 OSS)

```bash
# from the repo root; needs k6 on PATH and the Python deps installed
bash tests/team/member3/perf/run_perf.sh
```
`run_perf.sh` writes `evidence/perf/environment.txt` (commit, OS, CPU, versions), starts gunicorn (2 workers x 4 threads) per run, seeds the DB (`tools/seed.py`), runs `perf/transfer_load.js`, keeps raw k6 output (`k6_raw.json`, `k6_summary.json`, console log) per run, and `perf/summarise_k6.py` builds `evidence/perf/results.md` (p95, requests/s, failure % for the **measured window only**, computed from the raw points, not copied from the console).

Before spending 5 minutes on k6, `python tests/team/member3/perf/smoke_check.py` replays the same HTTP sequence (login, CSRF header, 20 POSTs) with `requests`; it passed against the seeded server (20 x HTTP 200 `Transfer successful.`, one TransferItem row afterwards). It is **not** a measurement.

## 3. Results

Measured window only (60 s after warm-up), computed from the raw k6 points (`evidence/perf/results.md`). Environment: `evidence/perf/environment.txt` (HP EliteBook, i5-1335U 12 threads, 15 GB, Ubuntu, Python 3.12.3, Django 6.1.3, gunicorn 27.0.1 with 2 workers x 4 threads, k6 v1.4.0, SQLite).

| Run | Requests | p95 (ms) | Requests/s | Unexpected failures (%) | p95 <= 500 ms | failures < 1 % |
|---|---|---|---|---|---|---|
| 1 user, run 1 | 271 | 19.3 | 4.6 | 0.00 | PASS | PASS |
| 1 user, run 2 | 271 | 18.9 | 4.6 | 0.00 | PASS | PASS |
| 5 users, run 1 | 1337 | 26.3 | 22.7 | 0.00 | PASS | PASS |
| 5 users, run 2 | 1343 | 27.1 | 22.8 | 0.00 | PASS | PASS |

**Interpretation.**
- **Limits:** all four runs met both limits. p95 was 19 to 27 ms against the 500 ms limit, about 18 to 26 times below it. Failures were 0% over about 3,200 measured requests.
- **Concurrency effect:** p95 with 5 users was about 35 to 45% higher than with 1 user (19 to 26-27 ms). Throughput scaled almost exactly 5x (4.6 to about 22.7 req/s), so the server was not saturated. A likely cause is the 5 writers queuing on SQLite's single write lock; this was not measured separately.
- **Repeatability:** the two runs of each setup differ by about 2 to 3% in p95, and request counts agree within 1%.
- **Throttling:** at about 4.6 req/s per user the app's own limit (100/second per user) was never reached.
- **Limits of the test:** one local laptop, SQLite, light load, a 0.2 s pause between requests per user, and e-mail going to the in-memory backend. It shows that normal use is fast; it does not find the breaking point or predict a production server. The 500 ms limit was set before testing and turned out generous; I did not tighten it afterwards.
- **First attempt discarded:** my first k6 attempt was invalid. The script lost its session cookie after one iteration, and only 1 to 5 requests were counted. That was a script fault, fixed with `noCookiesReset: true` and a per-VU login flag. The raw output of that attempt was deleted and is not used in this report.

## 4. Controlled failure-and-recovery (executed - `perf/test_failure_recovery.py`, 2/2 pass)

Pattern: inject failure with a test double -> verify persisted state -> restore dependency -> retry -> assert final state, no duplicates.

| Test | Operation | Injected failure | State after failure | Final state after retry |
|---|---|---|---|---|
| **REC-1** | Dispatch (`POST /api/complete-transfer/`) | `ShopItem.objects.get_or_create` raises `OperationalError("database is locked")` **after** the warehouse `UPDATE` already ran inside the transaction | HTTP 400; warehouse **10** (rolled back), 0 shop rows, request **still pending** | HTTP 200; warehouse **6** (decremented once), **1** shop row with qty 4, request removed |
| **REC-2** | Send request (`POST /api/submit-transfer-request/`) | e-mail dependency `SendEmail.compose` raises `ConnectionError` before `ordered` is written | HTTP 400; line still `ordered=False`, warehouse 10 | HTTP 200; exactly **1** TransferItem, `ordered=True`; a second retry answers "no outstanding items" and creates nothing |

Finding: the dispatch transaction (`transaction.atomic`) does roll back cleanly, which is the *good* behaviour. The weakness for recovery is M3-F01: because dispatch does not check for a pending request, a client that retries a dispatch whose response was lost **will** double-dispatch.

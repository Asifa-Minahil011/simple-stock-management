"""Turn the raw k6 output into the report table: p95 (ms), requests/s, % unexpected failures,
for the MEASURED window only (phase:measure), read from k6_raw.json - not from the console."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "evidence" / "perf"
LIMIT_P95, LIMIT_FAIL = 500.0, 1.0
rows = []
for run in sorted(p for p in OUT.iterdir() if p.is_dir()):
    raw = run / "k6_raw.json"
    if not raw.exists():
        continue
    durs, fails, total, t0, t1 = [], 0, 0, None, None
    for line in raw.open():
        o = json.loads(line)
        if o.get("type") != "Point":
            continue
        tags = o["data"].get("tags", {})
        if tags.get("phase") != "measure" or tags.get("name") != "POST /api/transfer/":
            continue
        if o["metric"] == "http_req_duration":
            durs.append(o["data"]["value"])
            ts = o["data"]["time"]
            t0, t1 = (ts if t0 is None else min(t0, ts)), (ts if t1 is None else max(t1, ts))
        if o["metric"] == "unexpected_failures":
            total += 1
            fails += int(o["data"]["value"])
    if not durs:
        continue
    durs.sort()
    p95 = durs[min(len(durs) - 1, int(round(0.95 * len(durs) + 0.5)) - 1)]
    from datetime import datetime
    span = (datetime.fromisoformat(t1) - datetime.fromisoformat(t0)).total_seconds() or 1
    rows.append((run.name, len(durs), p95, len(durs) / span, 100.0 * fails / max(total, 1)))

lines = [f"| Run | Requests | p95 (ms) | Requests/s | Unexpected failures (%) | p95 <= {LIMIT_P95:g} ms | failures < {LIMIT_FAIL:g} % |",
         "|---|---|---|---|---|---|---|"]
for n, c, p95, rps, f in rows:
    lines.append(f"| {n} | {c} | {p95:.1f} | {rps:.1f} | {f:.2f} | {'PASS' if p95 <= LIMIT_P95 else 'FAIL'} | {'PASS' if f < LIMIT_FAIL else 'FAIL'} |")
bad = [r[0] for r in rows if r[1] < 200]
if bad:
    lines.append("\nINVALID RUNS (fewer than 200 measured requests, check the workload): " + ", ".join(bad))
(OUT / "results.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))

// k6 workload for ONE operation: a shop user's "request a transfer"
//   POST /api/transfer/   {sku, transfer_quantity}
// It is a state-changing operation that is IDEMPOTENT per (user, SKU) - repeat calls
// update the same TransferItem row - so 60+ seconds of load does not grow the data.
//
// Usage (see run_perf.sh):   k6 run -e VUS=1 -e BASE=http://127.0.0.1:8765 transfer_load.js
//
// Targets are fixed BEFORE testing (docs/05_performance.md):
//   p95 of POST /api/transfer/ <= 500 ms      and      unexpected failures < 1 %
//
// Shape: a 10 s warm-up at the same VU count, then a 60 s MEASURED window that only starts
// once all VUs are running. Thresholds/metrics are evaluated on the measured window only.
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';
import exec from 'k6/execution';

const BASE = __ENV.BASE || 'http://127.0.0.1:8765';
const VUS = parseInt(__ENV.VUS || '1');
const MEASURE = __ENV.MEASURE || '60s';
const WARMUP = __ENV.WARMUP || '10s';

const unexpected = new Rate('unexpected_failures');
let loggedIn = false;   // module state is per-VU in k6

export const options = {
  noCookiesReset: true,   // keep the session + CSRF cookie across iterations
  scenarios: {
    warmup:  { executor: 'constant-vus', vus: VUS, duration: WARMUP, exec: 'run', tags: { phase: 'warmup' } },
    measure: { executor: 'constant-vus', vus: VUS, duration: MEASURE, startTime: WARMUP, exec: 'run', tags: { phase: 'measure' } },
  },
  thresholds: {
    'http_req_duration{name:POST /api/transfer/,phase:measure}': ['p(95)<=500'],
    'unexpected_failures{phase:measure}': ['rate<0.01'],
  },
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'max'],
};

function login(user) {
  const page = http.get(`${BASE}/accounts/login/`, { tags: { name: 'GET /accounts/login/' } });
  const token = page.cookies.csrftoken[0].value;
  const res = http.post(`${BASE}/accounts/login/`, { username: user, password: 'test-pass-123', csrfmiddlewaretoken: token },
    { redirects: 0, tags: { name: 'POST /accounts/login/' } });
  if (res.status !== 302) throw new Error(`login failed for ${user}: HTTP ${res.status}`);
}

export function run() {
  // one distinct seeded user per VU instance (seed.py creates perf1..perf20)
  const user = `perf${((exec.vu.idInTest - 1) % 20) + 1}`;
  if (!loggedIn) { login(user); loggedIn = true; }

  const jar = http.cookieJar();
  const csrf = jar.cookiesForURL(BASE + '/').csrftoken[0];
  const qty = 1 + (exec.vu.iterationInInstance % 5);          // 1..5, always valid (stock is huge)
  const res = http.post(`${BASE}/api/transfer/`, JSON.stringify({ sku: 'PERF-1', transfer_quantity: qty }), {
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf, Referer: BASE + '/' },
    tags: { name: 'POST /api/transfer/' },
  });
  const ok = check(res, {
    'status is 200': (r) => r.status === 200,
    'body says Transfer successful.': (r) => r.status === 200 && r.json('detail') === 'Transfer successful.',
  });
  unexpected.add(!ok);   // anything but the expected success counts as an unexpected failure
  sleep(0.2);            // think time: ~4-5 requests/s per user
}

#!/usr/bin/env bash
# Runs the 4 k6 runs required by the brief (1 user x2, 5 users x2) against ONE build on ONE
# machine, resetting to identical starting data before every run, and keeps the raw output.
#
#   bash tests/team/member3/perf/run_perf.sh            (from the repo root, k6 on PATH)
#
# Output: tests/team/member3/evidence/perf/<run>/{k6_summary.json,k6_raw.json,stdout.txt}
# plus evidence/perf/environment.txt
set -euo pipefail
cd "$(dirname "$0")/../../../.."          # repo root
export DJANGO_SETTINGS_MODULE=tests.team.member3.settings_m3
export M3_DB=${M3_DB:-/tmp/m3_perf.sqlite3}
PORT=${PORT:-8765}; BASE="http://127.0.0.1:${PORT}"
OUT=tests/team/member3/evidence/perf; mkdir -p "$OUT"

{
  echo "date:        $(date -Is)"
  echo "git commit:  $(git rev-parse HEAD)"
  echo "os:          $(uname -srm)"
  echo "cpu:         $(grep -m1 'model name' /proc/cpuinfo 2>/dev/null | cut -d: -f2 | xargs) x$(nproc)"
  echo "memory:      $(free -h 2>/dev/null | awk '/Mem:/{print $2}')"
  echo "python:      $(python3 --version)  django: $(python3 -c 'import django;print(django.__version__)')"
  echo "gunicorn:    $(python3 -m gunicorn --version | head -1)  (2 workers x 4 threads, sync+threads)"
  echo "k6:          $(k6 version)"
  echo "db:          SQLite file $M3_DB (settings: tests/team/member3/settings_m3.py)"
} | tee "$OUT/environment.txt"

run_one() {  # $1=name  $2=vus
  echo "=== $1 ($2 VU) ==="
  python3 tests/team/member3/tools/seed.py > /dev/null          # identical starting data
  python3 -m gunicorn ssm.wsgi:application --bind 127.0.0.1:$PORT --workers 2 --threads 4 \
        --log-level warning > "$OUT/gunicorn_$1.log" 2>&1 &
  GPID=$!; sleep 3
  mkdir -p "$OUT/$1"
  k6 run -e VUS="$2" -e BASE="$BASE" \
     --summary-export "$OUT/$1/k6_summary.json" --out json="$OUT/$1/k6_raw.json" \
     tests/team/member3/perf/transfer_load.js 2>&1 | tee "$OUT/$1/stdout.txt" || true   # thresholds may fail: the result is still data
  kill $GPID; wait $GPID 2>/dev/null || true
}

run_one u1_run1 1
run_one u1_run2 1
run_one u5_run1 5
run_one u5_run2 5
python3 tests/team/member3/perf/summarise_k6.py

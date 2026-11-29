#!/usr/bin/env bash
# OWASP ZAP PASSIVE scan while the Playwright tests run BOTH workflows.
# Passive = ZAP only observes the traffic the tests generate; it sends no attack requests.
#
# NOT EXECUTED in the authoring sandbox (no Docker / ZAP available there) - run it on your
# machine and keep the output as evidence:
#   bash tests/team/member3/security/run_zap_passive.sh
# Requires: docker, and the Python test dependencies installed (see ../README.md).
set -euo pipefail
cd "$(dirname "$0")/../../../.."
OUT=tests/team/member3/evidence/security/zap; mkdir -p "$OUT"
ZAP_PORT=8090

docker run -d --rm --name zap-passive --network host -u zap zaproxy/zap-stable \
  zap.sh -daemon -host 127.0.0.1 -port $ZAP_PORT -config api.disablekey=true \
  -config scanner.attackOnStart=false -config ajaxSpider.enabled=false >/dev/null
trap 'docker stop zap-passive >/dev/null 2>&1 || true' EXIT
for i in $(seq 1 60); do curl -s "http://127.0.0.1:$ZAP_PORT/JSON/core/view/version/" >/dev/null && break; sleep 2; done
curl -s "http://127.0.0.1:$ZAP_PORT/JSON/core/view/version/" | tee "$OUT/zap_version.json"; echo

# Drive both workflows (use cases + usability + role checks) THROUGH the proxy.
M3_PROXY="http://127.0.0.1:$ZAP_PORT" python -m pytest tests/team/member3/e2e tests/team/member3/security/test_access_matrix.py -q -p no:cacheprovider

# Let the passive scanner drain its queue, then export.
for i in $(seq 1 60); do
  left=$(curl -s "http://127.0.0.1:$ZAP_PORT/JSON/pscan/view/recordsToScan/" | python3 -c 'import sys,json;print(json.load(sys.stdin)["recordsToScan"])')
  [ "$left" = "0" ] && break; sleep 2
done
curl -s "http://127.0.0.1:$ZAP_PORT/JSON/core/view/alerts/" > "$OUT/zap_alerts.json"
curl -s "http://127.0.0.1:$ZAP_PORT/OTHER/core/other/htmlreport/" > "$OUT/zap_report.html"
python3 - <<PY
import json,collections
a=json.load(open("$OUT/zap_alerts.json"))["alerts"]
c=collections.Counter((x["risk"],x["alert"]) for x in a)
for (risk,name),n in sorted(c.items()): print(f"{risk:14} {name}  x{n}")
PY

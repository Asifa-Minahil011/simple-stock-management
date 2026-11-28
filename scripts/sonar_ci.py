"""
Prepare a throw-away SonarQube server inside CI: wait until it is up, replace the default
admin password, create the project, create a quality gate and attach it, then export a token.

Thresholds (change here, justify in the report):
  coverage            below  COVERAGE_MIN   -> gate fails   (measured locally: 36.5%)
  duplicated lines    above  DUPLICATION_MAX -> gate fails  (measured locally: 2.1%)
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HOST = "http://localhost:9000"
PROJECT = "stock-management"
GATE = "ssm-gate"
COVERAGE_MIN = "30"
DUPLICATION_MAX = "5"
OLD, NEW = "admin", "Ci-Passw0rd-12345!"


def call(method, path, data=None, user="admin", password=NEW):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(HOST + path, data=body, method=method)
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    req.add_header("Authorization", "Basic " + token)
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode()
    return json.loads(text) if text.strip().startswith("{") else text


def wait_until_up():
    for _ in range(90):
        try:
            with urllib.request.urlopen(HOST + "/api/system/status", timeout=10) as r:
                if json.loads(r.read().decode()).get("status") == "UP":
                    print("SonarQube is UP")
                    return
        except (urllib.error.URLError, ConnectionError, OSError, ValueError):
            pass
        time.sleep(5)
    sys.exit("SonarQube did not become ready in time")


wait_until_up()
call("POST", "/api/users/change_password",
     {"login": "admin", "previousPassword": OLD, "password": NEW}, password=OLD)
token = call("POST", "/api/user_tokens/generate",
             {"name": "ci", "type": "GLOBAL_ANALYSIS_TOKEN"})["token"]
print(f"::add-mask::{token}")
call("POST", "/api/projects/create", {"name": PROJECT, "project": PROJECT})
call("POST", "/api/qualitygates/create", {"name": GATE})
call("POST", "/api/qualitygates/create_condition",
     {"gateName": GATE, "metric": "coverage", "op": "LT", "error": COVERAGE_MIN})
call("POST", "/api/qualitygates/create_condition",
     {"gateName": GATE, "metric": "duplicated_lines_density", "op": "GT", "error": DUPLICATION_MAX})
call("POST", "/api/qualitygates/select", {"gateName": GATE, "projectKey": PROJECT})
with open(os.environ["GITHUB_ENV"], "a") as f:
    f.write(f"SONAR_TOKEN={token}\n")
print("SonarQube configured with gate", GATE)

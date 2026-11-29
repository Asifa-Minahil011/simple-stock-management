"""
Settings for MANUAL / TOOL runs of the app (Lighthouse, axe, ZAP, k6) - never
used by pytest and never for deployment.

 * plain HTTP on localhost (Secure cookies / SSL redirect / HSTS switched off)
 * database file chosen by $M3_DB (default /tmp/m3.sqlite3)
 * everything else (CSP, throttling, CSRF, axes, hashers) is the project's own
 * OfflineAssetsMiddleware serves /static/ and answers the two CDN hosts from
   local copies, so audits work without internet and with REAL Bootstrap CSS.
"""
import os
import tempfile
from pathlib import Path

os.environ.setdefault("DJANGO_SECRET_KEY", "m3-local-tool-run-key")
os.environ.setdefault("DJANGO_DEBUG", "False")
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost")
os.environ.setdefault("DB_NAME", "db.sqlite3")
os.environ.setdefault("ALLOW_PW_CHANGE", "True")
os.environ.setdefault("AXES_FAILURE_LIMIT", "1000")   # tool runs log in repeatedly
os.environ.setdefault("AXES_COOLOFF_TIME", "1")
os.environ.setdefault("MAIL_SERVICE_BACKEND", "django.core.mail.backends.locmem.EmailBackend")
os.environ.setdefault("MAIL_DEFAULT_FROM", "ssm-m3@example.com")
os.environ.setdefault("MAIL_SERVER_EMAIL", "ssm-m3@example.com")
os.environ.setdefault("LOG_FILE", os.devnull)

from ssm.settings import *  # noqa: E402,F401,F403
from ssm.settings import DATABASES, MIDDLEWARE  # noqa: E402

DATABASES["default"]["NAME"] = os.environ.get(
    "M3_DB", os.path.join(tempfile.gettempdir(), "m3.sqlite3")
)
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_SSL_REDIRECT = False
SECURE_HSTS_SECONDS = 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
LOGGING = {"version": 1, "disable_existing_loggers": False}
MIDDLEWARE = ["tests.team.member3.tools.offline_assets.OfflineAssetsMiddleware"] + list(MIDDLEWARE)

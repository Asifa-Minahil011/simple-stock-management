"""
Security controls #1 and #2 for the report (observation + source corroboration):

 SC-1  Session / CSRF cookie attributes      (source: ssm/settings.py)
 SC-2  Security response headers incl. CSP   (source: ssm/middleware.py, settings.py)

The live test server uses ssm.settings_test (plain HTTP), so Secure/HSTS are
deliberately off there; the production wiring is asserted by reading the base
settings with DEBUG=False in test_production_cookie_and_hsts_settings.
"""
import importlib
import os

import pytest

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]


def test_sc1_session_cookie_attributes(page, login, live_server, shop_user, app_config, record):
    login("shop1")
    cookies = {c["name"]: c for c in page.context.cookies()}
    sess, csrf = cookies["sessionid"], cookies["csrftoken"]
    obs = (f"sessionid: HttpOnly={sess['httpOnly']} SameSite={sess['sameSite']} Secure={sess['secure']}; "
           f"csrftoken: HttpOnly={csrf['httpOnly']} SameSite={csrf['sameSite']} Secure={csrf['secure']}")
    ok = sess["httpOnly"] and sess["sameSite"] == "Lax"
    record("SC1", "shop_user", "Inspect session cookie attributes after login",
           "sessionid HttpOnly+SameSite=Lax",
           "sessionid HttpOnly+SameSite=Lax" if ok else obs,
           obs + " (Secure off: test settings use HTTP)")
    assert sess["httpOnly"] is True          # JS cannot read the session id
    assert sess["sameSite"] == "Lax"
    # csrftoken is intentionally readable by the page's JavaScript (the app reads it)
    assert csrf["httpOnly"] is False


def test_production_cookie_and_hsts_settings(monkeypatch):
    """Source corroboration: with DEBUG off the base settings enable Secure cookies + HSTS."""
    env = {
        "DJANGO_SECRET_KEY": "x", "DJANGO_DEBUG": "False", "DJANGO_ALLOWED_HOSTS": "example.com",
        "DB_NAME": "db.sqlite3", "AXES_FAILURE_LIMIT": "3", "AXES_COOLOFF_TIME": "1",
        "MAIL_SERVICE_BACKEND": "x", "MAIL_DEFAULT_FROM": "a@b.c", "MAIL_SERVER_EMAIL": "a@b.c",
        "LOG_FILE": os.devnull,
    }
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    import ssm.settings as base
    s = importlib.reload(base)
    assert s.SESSION_COOKIE_SECURE is True and s.CSRF_COOKIE_SECURE is True
    assert s.SESSION_COOKIE_HTTPONLY is True
    assert s.SECURE_SSL_REDIRECT is True and s.SECURE_HSTS_SECONDS == 31536000


def test_sc2_security_headers(page, login, live_server, shop_user, app_config, record):
    login("shop1")
    h = {k.lower(): v for k, v in page.request.get(f"{live_server.url}/").headers.items()}
    want = {
        "x-content-type-options": "nosniff",
        "x-frame-options": "DENY",
    }
    csp = h.get("content-security-policy", "")
    obs = {k: h.get(k) for k in list(want) + ["referrer-policy", "cross-origin-opener-policy"]}
    obs["csp"] = csp
    record("SC2", "shop_user", "GET / : inspect security response headers",
           "nosniff, X-Frame-Options DENY, CSP present",
           "nosniff, X-Frame-Options DENY, CSP present"
           if all(h.get(k) == v for k, v in want.items()) and csp else str(obs), str(obs))
    for k, v in want.items():
        assert h.get(k) == v
    assert "object-src 'none'" in csp and "frame-ancestors 'none'" in csp
    # Documented weakness (SEC-02): CSP allows 'unsafe-inline' scripts.
    assert "'unsafe-inline'" in csp.split("script-src")[1].split(";")[0]

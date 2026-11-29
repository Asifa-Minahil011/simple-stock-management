"""Tool-run only: serve /static/ and local copies of the two CDN assets."""
import mimetypes
import re
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404

VENDOR = Path(__file__).resolve().parents[1] / "vendor"
CDN = {
    r"https://code\.jquery\.com/jquery-3\.7\.1\.min\.js": "/_vendor/jquery-3.7.1.min.js",
    r"https://cdn\.jsdelivr\.net/npm/bootstrap@5\.3\.8/dist/css/bootstrap\.min\.css": "/_vendor/bootstrap-5.3.8.min.css",
    r"https://cdn\.jsdelivr\.net/npm/bootstrap@5\.3\.0/dist/css/bootstrap\.min\.css": "/_vendor/bootstrap-5.3.0.min.css",
}


class OfflineAssetsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        if path.startswith("/_vendor/") or path.startswith("/static/"):
            root, rel = (VENDOR, path[len("/_vendor/"):]) if path.startswith("/_vendor/") else (Path(settings.STATIC_ROOT), path[len("/static/"):])
            f = (root / rel).resolve()
            if root.resolve() not in f.parents or not f.is_file():
                raise Http404
            return FileResponse(open(f, "rb"), content_type=mimetypes.guess_type(f.name)[0] or "application/octet-stream")
        response = self.get_response(request)
        if response.get("Content-Type", "").startswith("text/html") and not response.streaming:
            body = response.content.decode("utf-8")
            for pattern, local in CDN.items():
                body = re.sub(pattern, local, body)
            response.content = body.encode("utf-8")
            response["Content-Length"] = str(len(response.content))
        return response

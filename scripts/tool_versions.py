"""Write docs/TOOL_VERSIONS.md with the tool versions found in this environment (run in WSL)."""
import pathlib
import platform
from importlib import metadata


def ver(pkg):
    try:
        return metadata.version(pkg)
    except metadata.PackageNotFoundError:
        return "not installed in this environment"


os_name = "unknown"
try:
    for line in open("/etc/os-release"):
        if line.startswith("PRETTY_NAME="):
            os_name = line.split("=", 1)[1].strip().strip('"')
except OSError:
    pass

rows = [
    ("WSL 2 distribution (mutation testing, custom mutation script)", os_name),
    ("Python in WSL", platform.python_version()),
    ("Django", ver("Django")),
    ("Django REST framework", ver("djangorestframework")),
    ("pytest", ver("pytest")),
    ("pytest-django", ver("pytest-django")),
    ("coverage.py", ver("coverage")),
    ("mutmut", ver("mutmut")),
    ("radon", ver("radon")),
    ("Python on Windows (editing, first test runs)", "3.13.14"),
    ("Git on Windows", "2.45.1.windows.1"),
    ("Docker", "29.8.0, build 88096ef"),
    ("WSL", "version 2"),
    ("SonarQube Community Build", "v26.11 (MQR mode)"),
    ("GitHub Actions runner", "ubuntu-latest with Python 3.12"),
]
lines = ["# Tool versions", "", "| Tool | Version |", "|---|---|"]
lines += [f"| {name} | {value} |" for name, value in rows]
out = pathlib.Path(__file__).resolve().parent.parent / "docs" / "TOOL_VERSIONS.md"
out.parent.mkdir(exist_ok=True)
out.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
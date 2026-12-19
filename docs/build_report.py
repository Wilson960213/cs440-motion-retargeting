#!/usr/bin/env python3
"""Rebuild docs/cs440_final_report.pdf from docs/cs440_final_report.html.

Uses headless Chrome / Chromium (the CSS @page rules produce the A4 layout and the
running footer). No extra Python packages are needed.

Run:  python3 docs/build_report.py
Env:  CHROME=/path/to/chrome   (optional; common macOS/Linux/Windows paths are tried)
"""
import os
import shutil
from pathlib import Path
import tempfile
from e5_report import update
from extension_report import update_extension
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(HERE, "cs440_final_report.html")
PDF = os.path.join(HERE, "cs440_final_report.pdf")

CANDIDATES = [
    os.environ.get("CHROME", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]
chrome = next((p for p in CANDIDATES if p and os.path.exists(p)), None)
if not chrome:
    sys.exit("Chrome/Chromium not found; set CHROME=/path/to/chrome")

update(Path(HTML))
update_extension(Path(HTML))
cmd = [
    chrome,
    "--headless=new",
    "--disable-gpu",
    "--no-pdf-header-footer",
    f"--print-to-pdf={PDF}",
    Path(HTML).as_uri(),
]
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
    cmd.insert(1, f"--user-data-dir={profile}")
    subprocess.run(cmd, check=True, timeout=90)
print("wrote", PDF, os.path.getsize(PDF), "bytes")
try:
    import pymupdf
    d = pymupdf.open(PDF)
    print("pages:", d.page_count)
except Exception:
    pass

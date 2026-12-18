#!/usr/bin/env python3
"""
Captures live screenshots of the Node-RED SCADA Dashboard, Node-RED Flow Editor,
and OpenPLC Web Interface using local Chrome/Edge headless mode.
"""

import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
SHOT_DIR = PROJECT_DIR / "evidence" / "screenshots"
CRED_FILE = Path.home() / ".ics_lab_cache" / "ics_credentials.json"

BROWSER_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_browser() -> str:
    for p in BROWSER_CANDIDATES:
        if os.path.exists(p):
            return p
    raise FileNotFoundError("Chrome or Edge not found for headless screenshot capture.")


def capture_url(browser: str, url: str, out_png: Path, wait_ms: int = 4500, size: str = "1440,950"):
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--ignore-certificate-errors",
        f"--window-size={size}",
        f"--virtual-time-budget={wait_ms}",
        f"--screenshot={out_png}",
        url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    if out_png.exists() and out_png.stat().st_size > 1000:
        print(f"[OK] Captured {out_png.name} ({out_png.stat().st_size} bytes)")
    else:
        print(f"[WARN] Failed capturing {url}: rc={res.returncode} {res.stderr[:200]}")


def main():
    browser = find_browser()
    print(f"Using browser: {browser}")
    creds = json.loads(CRED_FILE.read_text(encoding="utf-8-sig"))
    user = creds["scada_user"]
    pw = creds["scada_password"]
    mode = sys.argv[1] if len(sys.argv) > 1 else "hardened"

    if mode == "baseline":
        capture_url(browser, "http://127.0.0.1:1880/ui/", SHOT_DIR / "01_scada_dashboard_live.png", wait_ms=6000)
        capture_url(browser, "http://127.0.0.1:1880/", SHOT_DIR / "02_nodered_flows.png", wait_ms=5000)
        capture_url(browser, "http://127.0.0.1:8080/login", SHOT_DIR / "03_openplc_webui.png", wait_ms=4000)
    else:
        # Authenticated HTTPS capture using embedded credentials for headless local capture
        from urllib.parse import quote
        enc_pw = quote(pw, safe="")
        capture_url(browser, f"https://{user}:{enc_pw}@127.0.0.1:8443/ui/", SHOT_DIR / "04_scada_dashboard_hardened_https.png", wait_ms=6500)
        capture_url(browser, "http://127.0.0.1:8080/login", SHOT_DIR / "03_openplc_webui.png", wait_ms=4000)


if __name__ == "__main__":
    main()

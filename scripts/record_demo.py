#!/usr/bin/env python3
"""Record the demo video: real screencast of the dashboard in headless Chromium.

Usage (from repo root, with the local server running):
  python3 -m http.server 8123 &   # serve repo root (app.js fetches ../data/survival.json)
  ~/workspace/superteam/.venv-video/bin/python scripts/record_demo.py
  # -> docs/demo-video/demo.webm, then ffmpeg -> docs/demo-video/demo.mp4

No audio: the video is a silent walkthrough. Narration text lives in
docs/demo-video/STORYBOARD.md for a voiceover re-record.
"""
import os, time, glob
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "demo-video")
os.makedirs(OUT, exist_ok=True)
URL = "http://localhost:8123/public/index.html"

def slow_scroll(page, target, steps=6, pause=1.0):
    for i in range(1, steps + 1):
        y = int(target * i / steps)
        page.evaluate(f"window.scrollTo({{top: {y}, behavior: 'instant'}})")
        time.sleep(pause)

with sync_playwright() as p:
    import glob as _glob
    candidates = [
        os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell"),
        os.path.expanduser("~/.cache/ms-playwright/chromium-1255/chrome-linux/chrome"),
        "/opt/meta-chromium/chrome",
    ]
    exe = next((c for c in candidates if os.path.exists(c)), None)
    print("browser executable:", exe or "(playwright default)")
    browser = p.chromium.launch(executable_path=exe, args=["--no-sandbox"]) if exe else p.chromium.launch(args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800},
                              record_video_dir=OUT,
                              record_video_size={"width": 1280, "height": 800})
    page = ctx.new_page()
    page.goto(URL)
    page.wait_for_timeout(3000)  # let data render
    height = page.evaluate("document.body.scrollHeight")
    slow_scroll(page, height, steps=10, pause=2.5)         # walk down slowly
    page.wait_for_timeout(1000)
    # use the DEX filter live, then keep scrolling a little
    page.select_option("#dex-filter", "pumpswap")
    page.wait_for_timeout(4000)
    page.select_option("#dex-filter", "all")
    page.wait_for_timeout(3000)
    page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
    page.wait_for_timeout(4000)
    ctx.close()
    browser.close()

for f in glob.glob(os.path.join(OUT, "page@*.webm")):
    os.rename(f, os.path.join(OUT, "demo.webm"))
    print("VIDEO: demo.webm", os.path.getsize(os.path.join(OUT, "demo.webm")), "bytes")

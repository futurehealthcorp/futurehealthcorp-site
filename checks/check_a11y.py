#!/usr/bin/env python3
"""Accessibility checks: text contrast of design tokens, alt text, lang, reduced motion.

    python3 checks/check_a11y.py dist
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import content_pages, html_files, url_path  # noqa: E402
from contrast import token_pairs_failing  # noqa: E402
from serve import serve  # noqa: E402

TOKENS = Path(__file__).resolve().parents[1] / "src" / "styles" / "tokens.css"
# (foreground, background, minimum ratio). Text pairs need 4.5; the signal colour
# is used only for lines and graphics, which need 3.
TEXT_PAIRS = [
    ("ink", "bg", 4.5), ("muted", "bg", 4.5), ("muted", "surface", 4.5),
    ("accent", "bg", 4.5), ("accent", "surface", 4.5), ("#FFFFFF", "accent", 4.5),
    ("band-ink", "band-bg", 4.5), ("band-bg", "band-accent", 4.5),
    ("signal", "surface", 3.0),
]

_IMG = re.compile(r"<img\b[^>]*>", re.I)
_SVG_IMG = re.compile(r"<svg\b[^>]*\brole=[\"']img[\"'][^>]*>", re.I)
_HTML = re.compile(r"<html\b[^>]*>", re.I)


def static_problems(root):
    root = Path(root)
    out = []
    for f in content_pages(root):
        page, text = url_path(root, f), f.read_text(encoding="utf-8")
        if any(not re.search(r"\balt\s*=", tag, re.I) for tag in _IMG.findall(text)):
            out.append(f"{page}: <img> without alt")
        if any("aria-label" not in tag for tag in _SVG_IMG.findall(text)):
            out.append(f"{page}: <svg role=img> without aria-label")
        m = _HTML.search(text)
        if not m or "lang=" not in m.group(0):
            out.append(f"{page}: <html> without lang")
    return out


_RUNNING = """() => [...document.querySelectorAll('*')]
  .filter(el => getComputedStyle(el).animationName !== 'none')
  .map(el => el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.split(' ')[0] : ''))"""


def motion_problems(root):
    root = Path(root)
    out = []
    with serve(root) as base, sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(reduced_motion="reduce")
        for f in content_pages(root):
            path = url_path(root, f)
            page.goto(base + path, wait_until="load")
            for el in page.evaluate(_RUNNING):
                out.append(f"{path}: animation still running under reduced motion on {el}")
        browser.close()
    return out


def main(argv):
    if not argv:
        print("usage: check_a11y.py <dist-dir>", file=sys.stderr)
        return 2
    root = Path(argv[0])
    if not root.is_dir() or not html_files(root):
        print(f"FAIL no HTML files found in {root}")
        return 1
    problems = token_pairs_failing(TOKENS, TEXT_PAIRS) + static_problems(root) + motion_problems(root)
    for x in problems:
        print(f"FAIL {x}")
    if problems:
        return 1
    print("OK a11y: contrast, alt text, lang and reduced motion")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Accessibility checks: text contrast of design tokens, alt text, lang, reduced motion.

Reduced motion is checked with document.getAnimations() (CSS animations and
transitions) and by looking for <video> elements that are playing; a <video
autoplay> attribute is also rejected statically. SMIL animation is out of scope.

    python3 checks/check_a11y.py dist
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import _DROP, content_pages, html_files, url_path  # noqa: E402
from contrast import token_pairs_failing  # noqa: E402
from serve import serve  # noqa: E402

TOKENS = Path(__file__).resolve().parents[1] / "src" / "styles" / "tokens.css"
# (foreground, background, minimum ratio). Text pairs need 4.5; the signal colour
# is used only for lines and graphics, which need 3.
TEXT_PAIRS = [
    ("ink", "bg", 4.5), ("muted", "bg", 4.5), ("muted", "surface", 4.5),
    ("accent", "bg", 4.5), ("accent", "surface", 4.5), ("surface", "accent", 4.5),
    ("band-ink", "band-bg", 4.5), ("band-bg", "band-accent", 4.5),
    ("signal", "surface", 3.0),
    ("error", "bg", 4.5), ("error", "surface", 4.5),
    ("surface", "accent-hover", 4.5), ("band-bg", "band-accent-hover", 4.5),
    ("band-muted", "band-bg", 4.5),
    ("surface", "hero-scrim", 4.5), ("band-ink", "hero-scrim", 4.5), ("band-accent", "hero-scrim", 4.5),
]

_IMG = re.compile(r"<img\b[^>]*>", re.I)
_ROLE_IMG = re.compile(r"<([a-z][\w-]*)\b[^>]*\brole=[\"']img[\"'][^>]*>", re.I)
_ALT = re.compile(r"(?<=\s)alt(?=[\s=>/])", re.I)
_LABEL = re.compile(r"""(?<![\w-])aria-label\s*=\s*(?:"[^"]+"|'[^']+')""", re.I)
_HTML = re.compile(r"<html\b[^>]*>", re.I)
# autoplay as an attribute name (preceded by whitespace), not data-autoplay or a value
_VIDEO_AUTOPLAY = re.compile(r"<video\b[^>]*(?<=\s)autoplay(?=[\s=>/])[^>]*>", re.I)


def static_problems(root):
    root = Path(root)
    out = []
    for f in content_pages(root):
        page = url_path(root, f)
        raw = f.read_text(encoding="utf-8")
        text = _DROP.sub(" ", raw)
        if any(not _ALT.search(tag) for tag in _IMG.findall(text)):
            out.append(f"{page}: <img> without alt")
        for m in _ROLE_IMG.finditer(text):
            if not _LABEL.search(m.group(0)):
                out.append(f"{page}: <{m.group(1).lower()} role=img> without aria-label")
        if _VIDEO_AUTOPLAY.search(text):
            out.append(f"{page}: <video autoplay> ignores reduced motion")
        m = _HTML.search(raw)
        if not m or "lang=" not in m.group(0):
            out.append(f"{page}: <html> without lang")
    return out


_RUNNING = """() => document.getAnimations()
  .filter(a => a.playState === 'running')
  .map(a => {
    const t = a.effect && a.effect.target;
    if (!t) return '(detached)';
    const cls = typeof t.className === 'string' && t.className.trim() ? '.' + t.className.trim().split(/\\s+/)[0] : '';
    return t.tagName.toLowerCase() + cls + (a.effect.pseudoElement || '');
  })"""


_PLAYING = "() => [...document.querySelectorAll('video')].filter(v => !v.paused).length"


def motion_problems(root):
    root = Path(root)
    out = []
    with serve(root) as base, sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(reduced_motion="reduce")
        for f in content_pages(root):
            path = url_path(root, f)
            page.goto(base + path, wait_until="load")
            page.wait_for_timeout(300)  # let load-time scripts start their transitions
            for el in page.evaluate(_RUNNING):
                out.append(f"{path}: animation still running under reduced motion on {el}")
            if page.locator("video").count():
                page.wait_for_timeout(500)  # give a video time to start
                if page.evaluate(_PLAYING) > 0:
                    out.append(f"{path}: video playing under reduced motion")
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

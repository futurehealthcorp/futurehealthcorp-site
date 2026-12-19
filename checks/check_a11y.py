#!/usr/bin/env python3
"""Accessibility checks: text contrast of design tokens, alt text, lang, reduced motion,
tap-target size and text size.

Reduced motion is checked with document.getAnimations() (CSS animations and
transitions) and by looking for <video> elements that are playing; a <video
autoplay> attribute is also rejected statically. SMIL animation is out of scope.

At a phone viewport, every visible control (a, button, summary, input, select, textarea)
must be at least 24x24 px (WCAG 2.5.8), except inline links inside running text and
controls hidden from people (aria-hidden or tabindex=-1, e.g. a spam honeypot); and no
visible text may be smaller than 12 px.

Every photo served from /_astro/ with a non-empty alt must say what it is: it sits inside an
element with data-image-note="design-render|illustrative" (the visible label), or it is a
Markdown image whose paragraph is followed directly by an italic caption paragraph.

    python3 checks/check_a11y.py dist
"""
import re
import sys
from html.parser import HTMLParser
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
IMAGE_NOTES = {"design-render", "illustrative"}
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
_CAPTIONED = re.compile(r"""(?is)<p>\s*<img\b[^>]*\bsrc\s*=\s*["']([^"']+)["'][^>]*>\s*</p>\s*<p>\s*<em>[^<]+</em>\s*</p>""")


class _Photos(HTMLParser):
    """Collects /_astro/ images with alt text that are not inside a labelled element."""

    def __init__(self, captioned):
        super().__init__()
        self.stack, self.captioned, self.unlabelled = [], captioned, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "img":
            src, alt = a.get("src") or "", (a.get("alt") or "").strip()
            labelled = any(note in IMAGE_NOTES for _, note in self.stack)
            if src.startswith("/_astro/") and alt and not labelled and src not in self.captioned:
                self.unlabelled.append(src.rsplit("/", 1)[-1])
            return
        if tag not in _VOID:
            self.stack.append((tag, a.get("data-image-note")))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break


def unlabelled_photos(raw):
    p = _Photos(set(_CAPTIONED.findall(raw)))
    p.feed(raw)
    return p.unlabelled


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
        out += [f"{page}: image {name} has no image-note label" for name in unlabelled_photos(raw)]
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


MIN_TARGET = 24
MIN_TEXT = 12
_SIZES = r"""([minTarget, minText]) => {
  const out = [];
  const shown = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const hidden = e => e.closest('[aria-hidden="true"]') || e.getAttribute('tabindex') === '-1';
  for (const e of document.querySelectorAll('a, button, summary, input:not([type=hidden]), select, textarea')) {
    if (!shown(e) || hidden(e) || getComputedStyle(e).display === 'inline') continue;
    const r = e.getBoundingClientRect();
    if (r.width < minTarget - 0.5 || r.height < minTarget - 0.5) {
      const label = (e.textContent || e.getAttribute('aria-label') || e.name || '').trim().replace(/\s+/g, ' ').slice(0, 40);
      out.push(`tap target ${e.tagName.toLowerCase()} "${label}" is ${Math.round(r.width)}x${Math.round(r.height)}px (min ${minTarget}x${minTarget})`);
    }
  }
  for (const e of document.querySelectorAll('body *')) {
    if (!shown(e) || e.closest('[aria-hidden="true"]')) continue;
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const px = parseFloat(getComputedStyle(e).fontSize);
    if (px < minText - 0.01) out.push(`text "${e.textContent.trim().replace(/\s+/g, ' ').slice(0, 40)}" is ${Math.round(px * 10) / 10}px (min ${minText}px)`);
  }
  return [...new Set(out)];
}"""


def size_problems(root):
    root = Path(root)
    out = []
    with serve(root) as base, sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 375, "height": 812}, reduced_motion="reduce")
        for f in content_pages(root):
            path = url_path(root, f)
            page.goto(base + path, wait_until="load")
            out += [f"{path}: {x}" for x in page.evaluate(_SIZES, [MIN_TARGET, MIN_TEXT])]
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
    problems = (token_pairs_failing(TOKENS, TEXT_PAIRS) + static_problems(root)
                + motion_problems(root) + size_problems(root))
    for x in problems:
        print(f"FAIL {x}")
    if problems:
        return 1
    print("OK a11y: contrast, alt text, lang, reduced motion, tap targets and text size")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

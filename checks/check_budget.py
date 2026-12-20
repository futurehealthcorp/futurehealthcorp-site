#!/usr/bin/env python3
"""Fail if the built site exceeds its size budget (uncompressed bytes).

    python3 checks/check_budget.py dist

Page weight: each content page, opened in a browser at 1440x900 with 2x pixel density and
scrolled to the bottom so lazy images load (images hidden with display:none never load and
are not waited for), may download at most PAGE_LIMIT bytes in total
(HTML, CSS, JS, images, fonts). This is what a visitor actually waits for, so the site as a
whole can grow (for example by adding photos to more pages) without any page getting slower.
Background video under /media/ is excluded from page weight and has its own budget: it is
fetched only after the page has rendered, and only when the visitor has not asked for
reduced motion or data saving.
Every file also has a per-file limit; share cards under /og/journal/ (fetched only by
link-preview crawlers) have their own.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import content_pages, url_path  # noqa: E402
from serve import serve  # noqa: E402

PAGE_LIMIT = 1_000_000
FILE_LIMIT = 400_000
MEDIA_TOTAL_LIMIT = 3_000_000
MEDIA_FILE_LIMIT = 2_000_000
VIDEO_SUFFIXES = {".mp4", ".webm"}
SHARE_CARD_LIMIT = 150_000

_LOAD = r"""async () => {
  for (let y = 0; y < document.body.scrollHeight; y += innerHeight / 2) {
    scrollTo(0, y); await new Promise(r => setTimeout(r, 40));
  }
  await Promise.all([...document.images].filter(i => i.getClientRects().length).map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
  await document.fonts.ready;
  const seen = {};
  for (const e of performance.getEntriesByType('navigation').concat(performance.getEntriesByType('resource'))) {
    if (!e.name.startsWith(location.origin)) continue;
    seen[e.name] = Math.max(seen[e.name] || 0, e.encodedBodySize || e.transferSize || 0);
  }
  return Object.entries(seen);
}"""


def is_share_card(rel):
    return rel.parts[:2] == ("og", "journal") and rel.suffix.lower() in (".png", ".jpg")


def is_media(rel):
    return rel.parts[:1] == ("media",) and rel.suffix.lower() in VIDEO_SUFFIXES


def check(root, file_limit=FILE_LIMIT, media_total_limit=MEDIA_TOTAL_LIMIT, media_file_limit=MEDIA_FILE_LIMIT):
    """Per-file limits and the video total (static, no browser)."""
    root = Path(root)
    files = sorted(p for p in root.rglob("*") if p.is_file())
    out = []
    media = [p for p in files if is_media(p.relative_to(root))]
    media_total = sum(p.stat().st_size for p in media)
    if media_total > media_total_limit:
        out.append(f"media total {media_total} bytes > {media_total_limit}")
    for p in files:
        rel = p.relative_to(root)
        size = p.stat().st_size
        limit = media_file_limit if p in media else SHARE_CARD_LIMIT if is_share_card(rel) else file_limit
        if size > limit:
            out.append(f"file /{rel.as_posix()}: {size} bytes > {limit}")
    return out


def page_weights(root):
    """{page path: bytes downloaded}, video under /media/ excluded."""
    root = Path(root)
    out = {}
    with serve(root) as base, sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2,
                                  reduced_motion="reduce")
        page = ctx.new_page()
        for f in content_pages(root):
            path = url_path(root, f)
            page.goto(base + path, wait_until="load")
            entries = page.evaluate(_LOAD)
            out[path] = sum(n for url, n in entries if "/media/" not in url[len(base):])
        browser.close()
    return out


def page_problems(root, page_limit=PAGE_LIMIT):
    return [f"page {path}: {n} bytes > {page_limit}" for path, n in sorted(page_weights(root).items()) if n > page_limit]


def main(argv):
    if not argv:
        print("usage: check_budget.py <dist-dir>", file=sys.stderr)
        return 2
    root = Path(argv[0])
    files = [p for p in root.rglob("*") if p.is_file()] if root.is_dir() else []
    if not files:
        print(f"FAIL no files found in {root}")
        return 1
    weights = page_weights(root) if content_pages(root) else {}
    problems = check(root) + [f"page {k}: {v} bytes > {PAGE_LIMIT}" for k, v in sorted(weights.items()) if v > PAGE_LIMIT]
    for x in problems:
        print(f"FAIL {x}")
    if problems:
        return 1
    media = sum(p.stat().st_size for p in files if is_media(p.relative_to(root)))
    heaviest = max(weights.items(), key=lambda kv: kv[1]) if weights else ("(none)", 0)
    print(f"OK budget: heaviest page {heaviest[0]} {heaviest[1] / 1e6:.2f} MB of {PAGE_LIMIT / 1e6:.1f} MB; "
          f"video {media / 1e6:.2f} MB of {MEDIA_TOTAL_LIMIT / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

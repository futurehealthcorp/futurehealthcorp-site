#!/usr/bin/env python3
"""Full-page screenshots of every page at phone, tablet and desktop widths.

    python3 checks/screenshots.py dist checks/out/shots

Fails if any page logs a console error or throws.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import content_pages, html_files, url_path  # noqa: E402
from serve import serve  # noqa: E402

WIDTHS = {"375": (375, 812), "768": (768, 1024), "1440": (1440, 900)}


def shoot(root, out_dir):
    root, out_dir = Path(root), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    errors, shots = [], []
    with serve(root) as base, sync_playwright() as p:
        browser = p.chromium.launch()
        for label, (w, h) in WIDTHS.items():
            page = browser.new_page(viewport={"width": w, "height": h}, reduced_motion="reduce")
            page.on("console", lambda m, page_=page: m.type == "error" and errors.append(f"{page_.url}: {m.text}"))
            page.on("pageerror", lambda e, page_=page: errors.append(f"{page_.url}: {e}"))
            for f in content_pages(root):
                path = url_path(root, f)
                resp = page.goto(base + path, wait_until="networkidle")
                if resp is None or not resp.ok:
                    errors.append(f"{page.url}: HTTP {resp.status if resp else 'no response'}")
                    continue
                # Scroll through the page so lazy-loaded images are in the shot.
                page.evaluate("""async () => {
                  for (let y = 0; y < document.body.scrollHeight; y += innerHeight / 2) {
                    scrollTo(0, y); await new Promise(r => setTimeout(r, 60));
                  }
                  scrollTo(0, 0);
                  await Promise.all([...document.images].filter(i => i.getClientRects().length).map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
                }""")
                name = (path.strip("/").replace("/", "_") or "home") + f"-{label}.png"
                page.screenshot(path=str(out_dir / name), full_page=True)
                shots.append(out_dir / name)
            page.close()
        browser.close()
    return shots, errors


def main(argv):
    if not argv:
        print("usage: screenshots.py <dist-dir> [out-dir]", file=sys.stderr)
        return 2
    if not Path(argv[0]).is_dir() or not html_files(argv[0]):
        print(f"FAIL no HTML files found in {argv[0]}")
        return 1
    shots, errors = shoot(argv[0], argv[1] if len(argv) > 1 else "checks/out/shots")
    for e in errors:
        print(f"FAIL {e}")
    print(f"{'FAIL' if errors else 'OK'} screenshots: {len(shots)} images in {Path(shots[0]).parent if shots else '-'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

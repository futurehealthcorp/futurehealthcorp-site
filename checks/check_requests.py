#!/usr/bin/env python3
"""Load every page in a real browser and fail on requests to hosts outside the allowlist.

    python3 checks/check_requests.py dist

Visitors in mainland China cannot reach Google and many CDNs, so the site
must load entirely from its own origin. Requests are intercepted and aborted,
never sent, so the check works offline.
"""
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import content_pages, html_files, url_path  # noqa: E402
from serve import serve  # noqa: E402

ALLOWED_HOSTS = {"api.web3forms.com"}


def check(root):
    root = Path(root)
    problems = set()
    with serve(root) as base, sync_playwright() as p:
        own = urlparse(base).netloc
        browser = p.chromium.launch()
        page = browser.new_page()
        current = {"path": "/"}

        def on_route(route):
            url = urlparse(route.request.url)
            if url.scheme in ("data", "blob") or url.netloc == own:
                return route.continue_()
            if url.hostname not in ALLOWED_HOSTS:
                problems.add(f"{current['path']}: {url.hostname}")
            return route.abort()

        page.route("**/*", on_route)
        for f in content_pages(root):
            current["path"] = url_path(root, f)
            page.goto(base + current["path"], wait_until="load")
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(300)
        browser.close()
    return sorted(problems)


def main(argv):
    if not argv:
        print("usage: check_requests.py <dist-dir>", file=sys.stderr)
        return 2
    root = Path(argv[0])
    if not root.is_dir() or not html_files(root):
        print(f"FAIL no HTML files found in {root}")
        return 1
    problems = check(root)
    for x in problems:
        print(f"FAIL external request {x}")
    if problems:
        return 1
    print(f"OK requests: {len(content_pages(root))} pages load only from their own origin")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

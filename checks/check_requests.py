#!/usr/bin/env python3
"""Load every page in a real browser and fail on requests to hosts outside the allowlist.

    python3 checks/check_requests.py dist

Visitors in mainland China cannot reach Google and many CDNs, so the site
must load entirely from its own origin. Requests are intercepted and aborted,
never sent, so the check works offline.

ALLOWED_HOSTS only suppresses the report: a request to an allowed host is
still aborted, never sent. A second, static pass scans the HTML and CSS for
resource URLs pointing at foreign hosts, which catches what a browser run
might not trigger. The browser pass runs at desktop and mobile widths.
"""
import re
from html.parser import HTMLParser
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import content_pages, html_files, url_path  # noqa: E402
from serve import serve  # noqa: E402

ALLOWED_HOSTS = {"api.web3forms.com"}
VIEWPORTS = [(1440, 900), (390, 844)]
# <link rel> values that make the browser fetch the target; "me", "canonical",
# "alternate" (alone) and friends are plain metadata and not resources.
FETCHING_RELS = {"stylesheet", "icon", "apple-touch-icon", "mask-icon", "manifest",
                 "preload", "prefetch", "modulepreload", "preconnect", "dns-prefetch"}

_CSS_URL = re.compile(r"""url\(\s*(['"]?)(.*?)\1\s*\)""", re.I | re.S)
_SRC_ATTRS = {"script": ["src"], "img": ["src", "srcset"], "source": ["src", "srcset"],
              "iframe": ["src"], "video": ["src", "poster"], "audio": ["src"]}


def classify_navigation(status):
    if status is None:
        return "navigation failed (no response)"
    if 200 <= status < 400:
        return None
    return f"navigation failed ({status})"


def _own_hosts(root):
    cname = Path(root) / "CNAME"
    if not cname.is_file():
        return set()
    name = cname.read_text(encoding="utf-8").strip().lower().removeprefix("www.")
    return {name, "www." + name} if name else set()


def _host(url):
    url = url.strip()
    if url.startswith("//"):
        url = "https:" + url
    if not re.match(r"https?://", url, re.I):
        return None
    return (urlparse(url).hostname or "").lower() or None


def _srcset_urls(value):
    return [part.split()[0] for part in value.split(",") if part.split()]


class _Resources(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls = []
        self._in_style = False

    def handle_endtag(self, tag):
        if tag == "style":
            self._in_style = False

    def handle_data(self, data):
        if self._in_style:
            self.urls += [m.group(2) for m in _CSS_URL.finditer(data)]

    def handle_starttag(self, tag, attrs):
        a = {k: v for k, v in attrs if v is not None}
        self._in_style = tag == "style"
        if tag == "link" and a.get("href"):
            if set(a.get("rel", "").lower().split()) & FETCHING_RELS:
                self.urls.append(a["href"])
        for name in _SRC_ATTRS.get(tag, []):
            if name in a:
                self.urls += _srcset_urls(a[name]) if name == "srcset" else [a[name]]
        if "style" in a:
            self.urls += [m.group(2) for m in _CSS_URL.finditer(a["style"])]


def static_problems(root):
    root = Path(root)
    own = _own_hosts(root)

    def foreign(url):
        h = _host(url)
        return h if h and h not in own and h not in ALLOWED_HOSTS else None

    problems = set()
    for f in content_pages(root):
        parser = _Resources()
        parser.feed(f.read_text(encoding="utf-8"))
        for u in parser.urls:
            if (h := foreign(u)):
                problems.add(f"{url_path(root, f)}: {h} (static)")
    for css in root.rglob("*.css"):
        for m in _CSS_URL.finditer(css.read_text(encoding="utf-8", errors="replace")):
            if (h := foreign(m.group(2))):
                problems.add(f"{url_path(root, css)}: {h} (static)")
    return sorted(problems)


def _scroll_through(page):
    page.evaluate(
        """async () => {
            const step = window.innerHeight;
            for (let i = 0; i < 200; i++) {
                window.scrollBy(0, step);
                await new Promise(r => setTimeout(r, 40));
                if (window.scrollY + window.innerHeight >= document.documentElement.scrollHeight) break;
            }
        }"""
    )


def check(root, settle_ms=1500, viewports=VIEWPORTS):
    """Browser pass: load every page at desktop and mobile widths."""
    root = Path(root)
    problems = set()
    with serve(root) as base, sync_playwright() as p:
        own = urlparse(base).netloc
        own_domain = _own_hosts(root)
        browser = p.chromium.launch()
        try:
            for width, height in viewports:
                ctx = browser.new_context(viewport={"width": width, "height": height},
                                          service_workers="block")
                current = {"path": "/"}

                def on_route(route):
                    url = urlparse(route.request.url)
                    if url.netloc == own:
                        return route.continue_()
                    if url.hostname not in ALLOWED_HOSTS and url.hostname not in own_domain:
                        problems.add(f"{current['path']}: {url.hostname}")
                    return route.abort()

                ctx.route("**/*", on_route)
                page = ctx.new_page()
                for f in content_pages(root):
                    current["path"] = url_path(root, f)
                    try:
                        resp = page.goto(base + current["path"], wait_until="networkidle")
                        bad = classify_navigation(resp.status if resp else None)
                        if bad:
                            problems.add(f"{current['path']}: {bad}")
                            continue
                        _scroll_through(page)
                        page.wait_for_timeout(settle_ms)
                    except Exception as e:  # noqa: BLE001
                        problems.add(f"{current['path']}: navigation failed ({type(e).__name__})")
                ctx.close()
        finally:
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
    problems = sorted(set(static_problems(root)) | set(check(root)))
    for x in problems:
        print(f"FAIL external request {x}")
    if problems:
        return 1
    print(f"OK requests: {len(content_pages(root))} pages load only from their own origin")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

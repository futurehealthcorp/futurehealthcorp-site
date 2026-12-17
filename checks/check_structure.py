#!/usr/bin/env python3
"""Structural rules for the built site.

    python3 checks/check_structure.py dist

1. Every content page has a primary nav (the first <nav aria-label="Primary">) that links
   to /products/, /platform/, /about/ and /contact/, and to /journal/ once the journal exists.
2. A FAQ item on a product page (<details ... data-products="a b">) must name that product.
3. The journal index (/journal/) lists its posts newest first, by <time datetime>.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import content_pages, html_files, url_path  # noqa: E402

BASE_NAV = ("/products/", "/platform/", "/about/", "/contact/")
_NAV = re.compile(r"""(?is)<nav\b[^>]*\baria-label\s*=\s*["']Primary["'][^>]*>(.*?)</nav>""")
_HREF = re.compile(r"""(?is)\bhref\s*=\s*["']([^"']*)["']""")
_FAQ = re.compile(r"""(?is)<details\b[^>]*\bdata-products\s*=\s*["']([^"']*)["']""")
_PRODUCT_PAGE = re.compile(r"^/products/([^/]+)/$")
_POSTS = re.compile(r"""(?is)<ul\b[^>]*\bclass\s*=\s*["'][^"']*\bposts\b[^"']*["'][^>]*>(.*?)</ul>""")
_DATETIME = re.compile(r"""(?is)<time\b[^>]*\bdatetime\s*=\s*["']([^"']+)["']""")


def required_nav(root):
    journal = (Path(root) / "journal" / "index.html").is_file()
    return BASE_NAV + (("/journal/",) if journal else ())


def check(root):
    root = Path(root)
    need = required_nav(root)
    problems = []
    for f in content_pages(root):
        page = url_path(root, f)
        raw = f.read_text(encoding="utf-8")
        nav = _NAV.search(raw)
        if not nav:
            problems.append(f"{page}: no primary nav")
        else:
            hrefs = set(_HREF.findall(nav.group(1)))
            problems += [f"{page}: primary nav missing {h}" for h in need if h not in hrefs]
        m = _PRODUCT_PAGE.match(page)
        if m:
            for listed in _FAQ.findall(raw):
                if m.group(1) not in listed.split():
                    problems.append(f"{page}: FAQ item for {listed or '(no product)'}")
        if page == "/journal/":
            lst = _POSTS.search(raw)
            dates = _DATETIME.findall(lst.group(1)) if lst else []
            if not dates:
                problems.append(f"{page}: no dated posts")
            elif dates != sorted(dates, reverse=True):
                problems.append(f"{page}: posts not newest first")
    return problems


def main(argv):
    if not argv:
        print("usage: check_structure.py <dist-dir>", file=sys.stderr)
        return 2
    root = Path(argv[0])
    if not root.is_dir() or not html_files(root):
        print(f"FAIL no HTML files found in {root}")
        return 1
    problems = check(root)
    for p in problems:
        print(f"FAIL {p}")
    if problems:
        return 1
    print(f"OK structure: {len(content_pages(root))} pages, nav, product FAQs and journal order")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

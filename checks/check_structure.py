#!/usr/bin/env python3
"""Structural rules for the built site.

    python3 checks/check_structure.py dist

1. Every content page has a primary nav (every <nav aria-label="Primary">) that links
   to /products/, /platform/, /about/ and /contact/, and to /journal/ once the journal exists.
2. A FAQ item on a product page (<details ... data-products="a b">) must name that product.
3. The journal index (/journal/) lists its posts newest first, by <time datetime>.
4. With --faq-dir DIR (the FAQ source folder), every /products/<id>/ page holds exactly as
   many FAQ items as there are FAQ files naming <id>, and /faq/ holds one per FAQ file.
5. A count of product lines written out in visible text ("three product lines") must equal
   the number of /products/<id>/ pages, so copy cannot go stale when a line is added.

    python3 checks/check_structure.py dist --faq-dir src/content/faq
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import content_pages, html_files, url_path, visible_text  # noqa: E402

BASE_NAV = ("/products/", "/platform/", "/about/", "/contact/")
_NAV = re.compile(r"""(?is)<nav\b[^>]*\baria-label\s*=\s*["']Primary["'][^>]*>(.*?)</nav>""")
_HREF = re.compile(r"""(?is)\bhref\s*=\s*["']([^"']*)["']""")
_DETAILS = re.compile(r"""(?is)<details\b([^>]*)>""")
_CLASS = re.compile(r"""(?is)\bclass\s*=\s*(?:"([^"]*)"|'([^']*)')""")
_PRODUCTS = re.compile(r"""(?is)\bdata-products\s*=\s*(?:"([^"]*)"|'([^']*)')""")
_PRODUCT_PAGE = re.compile(r"^/products/([^/]+)/$")
_POSTS = re.compile(r"""(?is)<ul\b[^>]*\bclass\s*=\s*["'][^"']*\bposts\b[^"']*["'][^>]*>(.*?)</ul>""")
_DATETIME = re.compile(r"""(?is)<time\b[^>]*\bdatetime\s*=\s*["']([^"']+)["']""")
_NUMBERS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
            "eleven", "twelve")
_LINE_COUNT = re.compile(r"(?i)\b(" + "|".join(_NUMBERS) + r"|\d+)\s+product\s+lines?\b")


def _stated_count(word):
    w = word.lower()
    return int(w) if w.isdigit() else _NUMBERS.index(w) + 1


def required_nav(root):
    journal = (Path(root) / "journal" / "index.html").is_file()
    return BASE_NAV + (("/journal/",) if journal else ())


def _faq_products(raw):
    """data-products value of each FAQ item (<details> whose class has the word faq-item)."""
    out = []
    for d in _DETAILS.finditer(raw):
        attrs = d.group(1)
        c = _CLASS.search(attrs)
        if not c or "faq-item" not in (c.group(1) or c.group(2) or "").split():
            continue
        p = _PRODUCTS.search(attrs)
        out.append((p.group(1) or p.group(2) or "") if p else "")
    return out


_PRODUCTS_LINE = re.compile(r"(?m)^products:[ \t]*\[([^\]]*)\][ \t]*$")


def faq_files(faq_dir):
    """One list of product ids per *.md file in faq_dir (frontmatter `products: [a, b]`)."""
    out = []
    for f in sorted(Path(faq_dir).glob("*.md")):
        m = _PRODUCTS_LINE.search(f.read_text(encoding="utf-8"))
        out.append([x.strip() for x in m.group(1).split(",") if x.strip()] if m else [])
    return out


def _faq_count_problems(root, faq_dir):
    files = faq_files(faq_dir)
    found = {}
    for f in content_pages(root):
        page = url_path(root, f)
        found[page] = len(_faq_products(f.read_text(encoding="utf-8")))
    ids = {m.group(1) for page in found if (m := _PRODUCT_PAGE.match(page))}
    ids |= {i for plist in files for i in plist}
    expected = [(f"/products/{i}/", sum(i in plist for plist in files)) for i in sorted(ids)]
    expected.append(("/faq/", len(files)))
    return [f"{page}: {found.get(page, 0)} FAQ items, expected {n}"
            for page, n in expected if found.get(page, 0) != n]


def check(root, faq_dir=None):
    root = Path(root)
    need = required_nav(root)
    problems = []
    pages = content_pages(root)
    n_products = sum(1 for f in pages if _PRODUCT_PAGE.match(url_path(root, f)))
    for f in pages:
        page = url_path(root, f)
        raw = f.read_text(encoding="utf-8")
        navs = _NAV.findall(raw)
        if not navs:
            problems.append(f"{page}: no primary nav")
        else:
            missing = {h for n in navs for h in need if h not in set(_HREF.findall(n))}
            problems += [f"{page}: primary nav missing {h}" for h in need if h in missing]
        for c in _LINE_COUNT.finditer(visible_text(raw)):
            if _stated_count(c.group(1)) != n_products:
                problems.append(f"{page}: says '{c.group(0)}', site has {n_products} product pages")
        m = _PRODUCT_PAGE.match(page)
        if m:
            for listed in _faq_products(raw):
                if m.group(1) not in listed.split():
                    problems.append(f"{page}: FAQ item for {listed or '(no product)'}")
        if page == "/journal/":
            lst = _POSTS.search(raw)
            dates = _DATETIME.findall(lst.group(1)) if lst else []
            if not dates:
                problems.append(f"{page}: no dated posts")
            elif dates != sorted(dates, reverse=True):
                problems.append(f"{page}: posts not newest first")
    if faq_dir is not None:
        problems += _faq_count_problems(root, faq_dir)
    return problems


def main(argv):
    argv = list(argv)
    faq_dir = None
    if "--faq-dir" in argv:
        i = argv.index("--faq-dir")
        if i + 1 >= len(argv):
            print("usage: check_structure.py <dist-dir> [--faq-dir DIR]", file=sys.stderr)
            return 2
        faq_dir = argv[i + 1]
        del argv[i:i + 2]
    if not argv:
        print("usage: check_structure.py <dist-dir> [--faq-dir DIR]", file=sys.stderr)
        return 2
    root = Path(argv[0])
    if not root.is_dir() or not html_files(root):
        print(f"FAIL no HTML files found in {root}")
        return 1
    problems = check(root, faq_dir)
    for p in problems:
        print(f"FAIL {p}")
    if problems:
        return 1
    print(f"OK structure: {len(content_pages(root))} pages, nav, product FAQs, journal order and product-line counts")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

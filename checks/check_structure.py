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
6. Journal cross links. Each /products/<id>/ page lists, in <section id="journal">, exactly
   the notes whose <section class="related"> links that product. On /journal/, each note's
   product tags equal its related products. Each note page links the next newer and next
   older note (<a class="newer|older">) in /journal/ list order, and nothing else.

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
_SECTION_JOURNAL = re.compile(r"""(?is)<section\b[^>]*\bid\s*=\s*["']journal["'][^>]*>(.*?)</section>""")
_RELATED = re.compile(r"""(?is)<section\b[^>]*\bclass\s*=\s*["'][^"']*\brelated\b[^"']*["'][^>]*>(.*?)</section>""")
_POST_PAGE = re.compile(r"^/journal/([^/]+)/$")
_PRODUCT_LINK = re.compile(r"^/products/([^/#]+)/(?:#journal)?$")
_A_TAG = re.compile(r"(?is)<a\b([^>]*)>")
_LI = re.compile(r"(?is)<li\b[^>]*>(.*?)</li>")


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


def _note_links(fragment):
    return sorted({h for h in _HREF.findall(fragment) if _POST_PAGE.match(h)})


def _product_ids(fragment):
    return sorted({m.group(1) for h in _HREF.findall(fragment) if (m := _PRODUCT_LINK.match(h))})


def _newer_older(raw):
    """{'newer': href, 'older': href} from <a class="newer"> / <a class="older">."""
    out = {}
    for m in _A_TAG.finditer(raw):
        c, h = _CLASS.search(m.group(1)), _HREF.search(m.group(1))
        if not c or not h:
            continue
        classes = (c.group(1) or c.group(2) or "").split()
        for kind in ("newer", "older"):
            if kind in classes:
                out[kind] = h.group(1)
    return out


def _journal_problems(root, pages):
    index = root / "journal" / "index.html"
    if not index.is_file():
        return []
    lst = _POSTS.search(index.read_text(encoding="utf-8"))
    order, tags = [], {}
    for item in _LI.findall(lst.group(1)) if lst else []:
        notes = [h for h in _HREF.findall(item) if _POST_PAGE.match(h)]
        if notes:
            order.append(notes[0])
            tags[notes[0]] = _product_ids(item)
    related, listed = {}, {}
    for f in pages:
        page = url_path(root, f)
        raw = f.read_text(encoding="utf-8")
        if _POST_PAGE.match(page):
            r = _RELATED.search(raw)
            related[page] = _product_ids(r.group(1)) if r else []
        elif m := _PRODUCT_PAGE.match(page):
            s = _SECTION_JOURNAL.search(raw)
            listed[m.group(1)] = _note_links(s.group(1)) if s else []
    problems = []
    for pid, got in sorted(listed.items()):
        want = sorted(n for n, ps in related.items() if pid in ps)
        if got != want:
            problems.append(f"/products/{pid}/: From the journal lists {', '.join(got) or 'nothing'}, "
                            f"expected {', '.join(want) or 'nothing'}")
    for i, note in enumerate(order):
        if note not in related:
            continue  # listed note without a page: check_links reports it
        if tags[note] != related[note]:
            problems.append(f"/journal/: tags for {note} are {', '.join(tags[note]) or 'none'}, "
                            f"expected {', '.join(related[note]) or 'none'}")
        links = _newer_older((root / note.strip("/") / "index.html").read_text(encoding="utf-8"))
        want = {"newer": order[i - 1] if i > 0 else None,
                "older": order[i + 1] if i + 1 < len(order) else None}
        for kind in ("newer", "older"):
            if links.get(kind) != want[kind]:
                problems.append(f"{note}: {kind} link {links.get(kind) or 'missing'}, expected {want[kind] or 'none'}")
    return problems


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
    problems += _journal_problems(root, pages)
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
    print(f"OK structure: {len(content_pages(root))} pages, nav, product FAQs, journal order, journal cross links and product-line counts")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

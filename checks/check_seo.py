#!/usr/bin/env python3
"""Search-engine metadata of the built site: structured data, share images and the feed.

    python3 checks/check_seo.py dist [--og-manifest scripts/og-journal.json]

1. Every <script type="application/ld+json"> parses as JSON.
2. No structured data discloses what the site deliberately does not: address, legal name,
   founders, employees, phone, tax ids (FORBIDDEN_KEYS, at any depth).
3. The home page declares an Organization.
4. /faq/ declares a FAQPage whose questions are exactly the FAQ items on the page, in order,
   each with a non-empty answer.
5. Each journal note declares a BlogPosting whose headline is the page's <h1>, and its
   og:image file exists in the build. With --og-manifest, the note's share card must have been
   drawn from the current title and cover (scripts/make_og.py writes the manifest; the cover is
   read from the <figure data-cover> image's file name).
6. Once the journal exists: /journal/rss.xml parses, links exactly the notes listed on
   /journal/, and every content page advertises it with <link rel="alternate">.
7. Once the journal exists, /journal/ shows a visible link to /journal/rss.xml.
"""
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import content_pages, html_files, url_path, visible_text  # noqa: E402

FORBIDDEN_KEYS = {"address", "legalName", "founder", "founders", "employee", "employees",
                  "member", "members", "telephone", "faxNumber", "taxID", "vatID",
                  "foundingLocation", "location"}
FEED = "/journal/rss.xml"
_LD = re.compile(r"""(?is)<script\b[^>]*\btype\s*=\s*["']?application/ld\+json["']?[^>]*>(.*?)</script>""")
_H1 = re.compile(r"(?is)<h1\b[^>]*>(.*?)</h1>")
_OG_IMAGE = re.compile(r"""(?is)<meta\b[^>]*\bproperty\s*=\s*["']og:image["'][^>]*\bcontent\s*=\s*["']([^"']+)["']""")
_ALTERNATE = re.compile(r"""(?is)<link\b(?=[^>]*\brel\s*=\s*["']alternate["'])(?=[^>]*\btype\s*=\s*["']application/rss\+xml["'])[^>]*\bhref\s*=\s*["']([^"']+)["']""")
_FAQ_SUMMARY = re.compile(r"""(?is)<details\b[^>]*\bclass\s*=\s*["'][^"']*\bfaq-item\b[^"']*["'][^>]*>\s*<summary\b[^>]*>(.*?)</summary>""")
_POST_PAGE = re.compile(r"^/journal/([^/]+)/$")
_POSTS = re.compile(r"""(?is)<ul\b[^>]*\bclass\s*=\s*["'][^"']*\bposts\b[^"']*["'][^>]*>(.*?)</ul>""")
_HREF = re.compile(r"""(?is)\bhref\s*=\s*["']([^"']+)["']""")
_COVER = re.compile(r"""(?is)<figure\b[^>]*\bdata-cover\b[^>]*>.*?<img\b[^>]*\bsrc\s*=\s*["']/_astro/([^"'./]+)\.""")
_FEED_LINK = re.compile(r"""(?is)<a\b[^>]*\bhref\s*=\s*["'](?:https://futurehealthcorp\.com)?/journal/rss\.xml["'][^>]*>(.*?)</a>""")


def _text(fragment):
    return visible_text(fragment)


def _walk(node):
    """Every dict inside a JSON value, depth first."""
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)


def structured_data(raw):
    """(parsed objects, problems) for the JSON-LD blocks of one page."""
    out, problems = [], []
    for block in _LD.findall(raw):
        try:
            out.append(json.loads(block))
        except ValueError as e:
            problems.append(f"invalid JSON-LD ({e.msg})")
    return out, problems


def _of_type(objs, t):
    return [d for d in _walk(objs) if d.get("@type") == t]


def _local(url):
    """Site path of an absolute or root-relative URL."""
    return urlparse(url).path or "/"


def check(root, og_manifest=None):
    root = Path(root)
    manifest = json.loads(Path(og_manifest).read_text(encoding="utf-8")) if og_manifest else None
    journal = (root / "journal" / "index.html").is_file()
    problems = []
    for f in content_pages(root):
        page = url_path(root, f)
        raw = f.read_text(encoding="utf-8")
        objs, bad = structured_data(raw)
        problems += [f"{page}: {b}" for b in bad]
        for d in _walk(objs):
            for k in sorted(FORBIDDEN_KEYS & d.keys()):
                problems.append(f"{page}: structured data discloses '{k}'")
        if page == "/" and not _of_type(objs, "Organization"):
            problems.append("/: no Organization structured data")
        if page == "/faq/":
            pages_q = [_text(s) for s in _FAQ_SUMMARY.findall(raw)]
            faq = _of_type(objs, "FAQPage")
            if not faq:
                problems.append("/faq/: no FAQPage structured data")
            else:
                qs = [q for q in faq[0].get("mainEntity", []) if isinstance(q, dict)]
                if [q.get("name") for q in qs] != pages_q:
                    problems.append(f"/faq/: FAQPage lists {len(qs)} questions, page shows {len(pages_q)} (or order/text differs)")
                for q in qs:
                    if not str((q.get("acceptedAnswer") or {}).get("text", "")).strip():
                        problems.append(f"/faq/: FAQPage question without answer: {q.get('name')}")
        m = _POST_PAGE.match(page)
        if m:
            nid = m.group(1)
            h1 = _H1.search(raw)
            title = _text(h1.group(1)) if h1 else ""
            posts = _of_type(objs, "BlogPosting")
            if not posts:
                problems.append(f"{page}: no BlogPosting structured data")
            elif posts[0].get("headline") != title:
                problems.append(f"{page}: BlogPosting headline differs from the <h1>")
            og = _OG_IMAGE.search(raw)
            img = _local(html.unescape(og.group(1))) if og else None
            if not img or not (root / img.lstrip("/")).is_file():
                problems.append(f"{page}: og:image {img or '(none)'} missing from the build")
            cov = _COVER.search(raw)
            if manifest is not None and manifest.get(nid) != {"title": title, "cover": cov.group(1) if cov else None}:
                problems.append(f"{page}: share card is stale or missing, run python3 scripts/make_og.py --journal")
        if page == "/journal/" and not any(_text(t) for t in _FEED_LINK.findall(raw)):
            problems.append(f"/journal/: no visible link to {FEED}")
        if journal and FEED not in [_local(h) for h in _ALTERNATE.findall(raw)]:
            problems.append(f"{page}: no RSS alternate link to {FEED}")
    if journal:
        problems += _feed_problems(root)
    return problems


def _feed_problems(root):
    feed = root / FEED.lstrip("/")
    if not feed.is_file():
        return [f"{FEED}: missing although the journal exists"]
    try:
        items = ET.parse(feed).getroot().findall("./channel/item")
    except ET.ParseError as e:
        return [f"{FEED}: not well-formed XML ({e})"]
    in_feed = sorted(_local(i.findtext("link", "")) for i in items)
    lst = _POSTS.search((root / "journal" / "index.html").read_text(encoding="utf-8"))
    listed = sorted(h for h in _HREF.findall(lst.group(1)) if _POST_PAGE.match(h)) if lst else []
    if in_feed != listed:
        return [f"{FEED}: {len(in_feed)} items, /journal/ lists {len(listed)} notes (or links differ)"]
    return []


def main(argv):
    argv = list(argv)
    manifest = None
    if "--og-manifest" in argv:
        i = argv.index("--og-manifest")
        if i + 1 >= len(argv):
            print("usage: check_seo.py <dist-dir> [--og-manifest FILE]", file=sys.stderr)
            return 2
        manifest = argv[i + 1]
        del argv[i:i + 2]
    if not argv:
        print("usage: check_seo.py <dist-dir> [--og-manifest FILE]", file=sys.stderr)
        return 2
    root = Path(argv[0])
    if not root.is_dir() or not html_files(root):
        print(f"FAIL no HTML files found in {root}")
        return 1
    problems = check(root, manifest)
    for p in problems:
        print(f"FAIL {p}")
    if problems:
        return 1
    print(f"OK seo: structured data, share cards and feed on {len(content_pages(root))} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

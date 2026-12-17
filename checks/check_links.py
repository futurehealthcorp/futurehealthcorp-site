#!/usr/bin/env python3
"""Check that every internal link and asset resolves, and old URLs redirect correctly.

    python3 checks/check_links.py dist [redirects.json]

redirects.json defaults to the file next to astro.config.mjs; it is the same
mapping Astro uses, so the two cannot drift apart. A redirect target with a #fragment must
point at a page that really has that id (outside comments, scripts, styles and templates).
"""
import html
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import html_files, redirect_target, url_path  # noqa: E402

_TAG = re.compile(r"""<(?:"[^"]*"|'[^']*'|[^>"'])*>""")
_ATTR = re.compile(
    r"""(?is)[\s/](href|src|srcset|content)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))"""
)
_DROP = re.compile(r"(?is)<(script|style|template)\b[^>]*>.*?</\1>")
_CSS_URL = re.compile(r"""(?i)url\(\s*(?:"([^"]*)"|'([^']*)'|([^)\s]*))\s*\)""")
_LOC = re.compile(r"(?is)<loc>\s*(.*?)\s*</loc>")
_SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)


DEFAULT_REDIRECTS = Path(__file__).resolve().parents[1] / "redirects.json"


_COMMENT = re.compile(r"(?s)<!--.*?-->")


def _has_id(text, frag):
    text = _DROP.sub(" ", _COMMENT.sub(" ", text))
    f = re.escape(frag)
    return re.search(rf"""(?i:\sid)\s*=\s*(?:"{f}"|'{f}'|{f}(?=[\s>]))""", text) is not None


def _values(text):
    """Yield (attr, value) for href/src/srcset/content inside real tags only."""
    for tag in _TAG.finditer(_DROP.sub(" ", text)):
        for m in _ATTR.finditer(tag.group(0)):
            attr = m.group(1).lower()
            value = next(g for g in m.groups()[1:] if g is not None)
            if attr == "srcset":
                for cand in value.split(","):
                    cand = cand.strip().split(None, 1)
                    if cand:
                        yield attr, cand[0]
            else:
                yield attr, value.strip()


def _domain(root):
    cname = root / "CNAME"
    if cname.is_file():
        return cname.read_text(encoding="utf-8").strip().lower() or None
    return None


def _own_path(value, domain):
    """Root-relative path for an own-domain absolute URL, else None."""
    if domain:
        for scheme in ("https://", "http://"):
            prefix = scheme + domain + "/"
            if value.lower().startswith(prefix):
                return "/" + value[len(prefix):]
    return None


def resolves(root, link):
    """True if link (root-relative) names a file or directory index in root.
    Exact case, percent-decoded, and never escaping root."""
    path = unquote(link.split("#", 1)[0].split("?", 1)[0])
    if not path:
        return True
    segs = []
    for seg in path.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if not segs:
                return False
            segs.pop()
        else:
            segs.append(seg)
    cur = Path(root)
    for seg in segs:
        if not cur.is_dir() or seg not in os.listdir(cur):
            return False
        cur = cur / seg
    if path.endswith("/") or cur.is_dir():
        return cur.is_dir() and (cur / "index.html").is_file()
    return cur.is_file()


def _check_value(root, page, attr, value, domain, problems):
    own = _own_path(value, domain)
    if own is not None:
        if not resolves(root, own):
            problems.append(f"{page}: broken link {own}")
        return
    if attr == "content":
        return
    if value.startswith("//") or value.startswith(("#", "?")):
        return
    if value.startswith("/"):
        if not resolves(root, value):
            problems.append(f"{page}: broken link {value}")
        return
    if value == "" or _SCHEME.match(value):
        return  # external, mailto:, tel:, data:, javascript:
    problems.append(f"{page}: relative link {value} (use a root-relative path)")


def check(root, redirects_file=DEFAULT_REDIRECTS):
    root = Path(root)
    domain = _domain(root)
    problems = []
    for f in html_files(root):
        page = url_path(root, f)
        for attr, value in _values(f.read_text(encoding="utf-8")):
            _check_value(root, page, attr, value, domain, problems)
    for css in sorted(root.rglob("*.css")):
        rel = css.relative_to(root).as_posix()
        for m in _CSS_URL.finditer(css.read_text(encoding="utf-8", errors="replace")):
            value = next(g for g in m.groups() if g is not None).strip()
            if value.lower().startswith("data:"):
                continue
            own = _own_path(value, domain)
            target = own if own is not None else value
            if target.startswith("/") and not target.startswith("//") and not resolves(root, target):
                problems.append(f"{rel}: broken url {value}")
    for sm in sorted(root.glob("sitemap*.xml")):
        for loc in _LOC.findall(sm.read_text(encoding="utf-8")):
            u = urlparse(html.unescape(loc))
            if domain and u.netloc.lower() != domain:
                problems.append(f"sitemap: foreign url {loc}")
            elif not resolves(root, u.path or "/"):
                problems.append(f"sitemap: missing page {u.path or '/'}")
    try:
        mapping = json.loads(Path(redirects_file).read_text(encoding="utf-8"))
        if not isinstance(mapping, dict):
            raise ValueError("expected a JSON object")
    except (OSError, ValueError) as e:
        problems.append(f"redirects file {redirects_file}: {e}")
        mapping = {}
    for old, new in mapping.items():
        stub = root / old.strip("/") / "index.html"
        label = old.rstrip("/") + "/"
        if not stub.is_file():
            problems.append(f"{label}: redirect page missing")
            continue
        actual = redirect_target(stub.read_text(encoding="utf-8"))
        if actual != new:
            problems.append(f"{label}: redirects to {actual}, expected {new}")
        if not resolves(root, new):
            problems.append(f"{label}: redirect target {new} does not exist")
        if "#" in new:
            path, frag = new.split("#", 1)
            target = root / path.strip("/") / "index.html"
            if not target.is_file():
                problems.append(f"{label}: cannot check anchor #{frag}: {path} is not a page")
            elif not _has_id(target.read_text(encoding="utf-8"), frag):
                problems.append(f"{label}: redirect anchor #{frag} missing on {path}")
    return sorted(set(problems))


def main(argv):
    if not argv:
        print("usage: check_links.py <dist-dir> [redirects.json]", file=sys.stderr)
        return 2
    root = Path(argv[0])
    if not root.is_dir() or not html_files(root):
        print(f"FAIL no HTML files found in {root}")
        return 1
    problems = check(root, argv[1] if len(argv) > 1 else DEFAULT_REDIRECTS)
    for p in problems:
        print(f"FAIL {p}")
    if problems:
        return 1
    print(f"OK links: {len(html_files(root))} files, all internal links and redirects resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

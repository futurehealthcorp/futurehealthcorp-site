#!/usr/bin/env python3
"""Check that every internal link and asset resolves, and old URLs redirect correctly.

    python3 checks/check_links.py dist [redirects.json]

redirects.json defaults to the file next to astro.config.mjs; it is the same
mapping Astro uses, so the two cannot drift apart.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import html_files, redirect_target, url_path  # noqa: E402

_ATTR = re.compile(r"""\b(href|src|srcset)\s*=\s*["']([^"']+)["']""", re.I)
DEFAULT_REDIRECTS = Path(__file__).resolve().parents[1] / "redirects.json"


def _targets(text):
    for attr, value in _ATTR.findall(text):
        if attr.lower() == "srcset":
            for cand in value.split(","):
                cand = cand.strip().split(" ")[0]
                if cand:
                    yield cand
        else:
            yield value


def resolves(root, link):
    path = link.split("#", 1)[0].split("?", 1)[0]
    if not path:
        return True
    rel = path.lstrip("/")
    if path.endswith("/"):
        return (root / rel / "index.html").is_file()
    return (root / rel).is_file() or (root / rel / "index.html").is_file()


def check(root, redirects_file=DEFAULT_REDIRECTS):
    root = Path(root)
    problems = []
    for f in html_files(root):
        page = url_path(root, f)
        text = f.read_text(encoding="utf-8")
        for link in _targets(text):
            if not link.startswith("/") or link.startswith("//"):
                continue  # external, mailto:, tel:, fragment-only, relative
            if not resolves(root, link):
                problems.append(f"{page}: broken link {link}")
    mapping = json.loads(Path(redirects_file).read_text(encoding="utf-8"))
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
    return sorted(set(problems))


def main(argv):
    root = Path(argv[0])
    problems = check(root, argv[1] if len(argv) > 1 else DEFAULT_REDIRECTS)
    for p in problems:
        print(f"FAIL {p}")
    if problems:
        return 1
    print(f"OK links: {len(html_files(root))} files, all internal links and redirects resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

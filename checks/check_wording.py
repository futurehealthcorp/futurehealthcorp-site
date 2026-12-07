#!/usr/bin/env python3
"""Fail if visible text in the built site makes claims we must not make.

    python3 checks/check_wording.py dist

Scans every HTML file, including redirect stubs. Reports the page and the
rule name only, never the matched text (the phone rule must not echo numbers).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import html_files, url_path, visible_text  # noqa: E402

RULES = [
    ("clinical-grade claim", re.compile(r"clinical[\s-]*grade", re.I)),
    ("FDA claim", re.compile(r"\bFDA[\s-]*(?:approved|cleared|certified)\b", re.I)),
    ("ranking claim", re.compile(r"(?<![\w&])#\s?1\b")),
    ("star rating", re.compile("[★☆⭐]")),
    ("old address", re.compile(r"Tech\s+Hub\s+Circle", re.I)),
    ("phone number", re.compile(r"(?:\+\d{1,3}[\s.-]?)?\(?\b\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b")),
]


def scan(root):
    found = []
    for f in html_files(root):
        text = visible_text(f.read_text(encoding="utf-8"))
        for name, rx in RULES:
            if rx.search(text):
                found.append((url_path(root, f), name))
    return found


def main(argv):
    root = Path(argv[0])
    found = scan(root)
    for page, rule in found:
        print(f"FAIL {page}: {rule}")
    if found:
        return 1
    print(f"OK wording: {len(html_files(root))} files clean")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

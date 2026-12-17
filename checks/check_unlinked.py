#!/usr/bin/env python3
"""Fail if the build, the tracked source or the git history contains a term that
links this site to other companies or projects.

    python3 checks/check_unlinked.py dist [--repo DIR [--history]]

The terms are not in this repo: they are read from a private file, $FH_UNLINKED_TERMS
or DEFAULT_TERMS. A missing or empty terms file is a failure, never a silent pass.

Terms file: one rule per line; blank lines and lines starting with # are ignored.
  some phrase    words joined by any run of separators, leading word boundary only,
                 case-insensitive; the label is the phrase
  re:PATTERN     raw case-insensitive regex; the label is PATTERN

Every file is read as bytes and searched both as latin-1 (so terms inside images and
other binaries are found) and as UTF-8; markup files are also searched after entity
decoding and tag removal. Prints the file and the rule label, once per pair.
"""
import html
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote_plus

# Next to the repo, not inside it: <sites>/private/ when the repo is <sites>/futurehealthcorp-src.
DEFAULT_TERMS = Path(__file__).resolve().parents[2] / "private" / "fhc-unlinked-terms.txt"
# Whitespace, hyphen, underscore, dot, soft hyphen, zero-width space/non-joiner/joiner,
# word joiner, BOM, middle dot, the Unicode dashes and minus signs, small and fullwidth
# hyphen-minus. Escapes, never literal invisible characters.
SEP = r"[\s\-_.\u00ad\u00b7\u200b\u200c\u200d\u2060\ufeff\u2010-\u2015\u2212\ufe63\uff0d]*"
# A phrase must not continue an ASCII word. ASCII only on purpose: a term right after
# CJK text (a Unicode word character) must still be caught.
NOT_AFTER_WORD = r"(?<![0-9A-Za-z_])"
MARKUP_SUFFIXES = {".html", ".htm", ".svg", ".xml", ".astro", ".md", ".mdx"}
USAGE = "usage: check_unlinked.py <dist-dir> [--repo DIR [--history]]"
_TAG = re.compile(r"<[^>]*>")


def terms_path():
    return Path(os.environ.get("FH_UNLINKED_TERMS") or DEFAULT_TERMS)


def load_rules(path):
    """Return [(label, regex)]; [] if the file is missing or has no rules."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    rules = []
    for n, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("re:"):
            label, pattern = line[3:], line[3:]
        else:
            label, pattern = line, NOT_AFTER_WORD + SEP.join(re.escape(w) for w in line.split())
        try:
            rules.append((label, re.compile(pattern, re.I)))
        except re.error as e:
            raise ValueError(f"line {n}: {e}") from None
    return rules


def _texts(name, data):
    """Every reading of a file a term could hide in."""
    utf8 = data.decode("utf-8", errors="replace")
    texts = [data.decode("latin-1"), utf8, unquote_plus(utf8)]
    if Path(name).suffix.lower() in MARKUP_SUFFIXES:
        texts += [
            html.unescape(utf8),                    # entities inside attributes
            html.unescape(_TAG.sub(" ", utf8)),     # text of adjacent elements kept apart
            html.unescape(_TAG.sub("", utf8)),      # a term split by inline tags
        ]
    return texts


def _labels(texts, rules):
    return [label for label, rx in rules if any(rx.search(t) for t in texts)]


def scan_dist(root, rules):
    root = Path(root)
    found = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = "/" + p.relative_to(root).as_posix()
        found += [(rel, label) for label in _labels(_texts(p.name, p.read_bytes()), rules)]
    return found


class NotAGitRepository(Exception):
    pass


def _git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if r.returncode != 0:
        raise NotAGitRepository(str(repo))
    return r.stdout


def scan_repo(repo, rules):
    repo = Path(repo)
    out = _git(repo, "ls-files", "-z")
    names = [n for n in out.decode("utf-8", errors="surrogateescape").split("\0") if n]
    found = []
    for rel in sorted(names):
        p = repo / rel
        if p.is_dir():          # submodule
            continue
        try:
            data = p.read_bytes()
        except FileNotFoundError:
            print(f"WARN {rel}: tracked but missing", file=sys.stderr)
            continue
        found += [(rel, label) for label in _labels(_texts(rel, data), rules)]
    return found


def scan_history(repo, rules):
    """Labels of rules that match anywhere in the history of every ref (patches,
    messages, authors; binary blobs included via --text)."""
    out = _git(repo, "log", "-p", "--all", "--text", "--no-ext-diff", "--no-textconv", "--no-color")
    utf8 = out.decode("utf-8", errors="replace")
    return _labels([out.decode("latin-1"), utf8, html.unescape(utf8), unquote_plus(utf8)], rules)


def _usage():
    print(USAGE, file=sys.stderr)
    return 2


def main(argv):
    if not argv or argv[0].startswith("--"):
        return _usage()
    root, repo, history = Path(argv[0]), None, False
    i = 1
    while i < len(argv):
        if argv[i] == "--repo":
            if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
                return _usage()
            repo, i = argv[i + 1], i + 2
        elif argv[i] == "--history":
            history, i = True, i + 1
        else:
            return _usage()
    if history and repo is None:
        return _usage()

    path = terms_path()
    try:
        rules = load_rules(path)
    except ValueError as e:
        print(f"FAIL bad rule in terms file {path}: {e}")
        return 1
    if not rules:
        print(f"FAIL terms file not found: {path}")
        return 1
    if not root.is_dir():
        print(f"FAIL no such directory {root}")
        return 1

    found = scan_dist(root, rules)
    try:
        if repo is not None:
            found += scan_repo(repo, rules)
        if history:
            found += [("history", label) for label in scan_history(repo, rules)]
    except NotAGitRepository:
        print(f"FAIL {repo}: not a git repository")
        return 1
    for where, label in found:
        print(f"FAIL {where}: {label}")
    if found:
        return 1
    print("OK unlinked: no traces of other companies or projects")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Fail if visible text in the built site makes claims we must not make.

    python3 checks/check_wording.py dist

Scans every HTML file, including redirect stubs: visible text plus alt/title/
aria-label/content attributes, tel: links and JSON-LD blocks. Reports the page and the
rule name only, never the matched text (the phone rule must not echo numbers).
Rules in CONTENT_ONLY (hype) skip redirect stubs, which echo old URLs that cannot change.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import attribute_text, html_files, redirect_target, url_path, visible_text  # noqa: E402

# Separator allowed between words: whitespace, hyphen, soft hyphen,
# zero-width space, and the Unicode dashes U+2010-U+2015.
SEP = r"[\s\-\u00ad\u200b\u2010-\u2015]"


class _Diagnostic:
    """Diagnostic claims, minus negated sentences and the phrase "in condition"."""

    _RX = re.compile(
        r"\b(?:diagnos(?:e|es|ing)|detect(?:s|ing)?|predict(?:s|ing)?|identif(?:y|ies|ying))\s+"
        r"(?:[\w'-]+\s+){0,3}"
        r"(?P<noun>diseases?|conditions?|illness(?:es)?|infections?)\b", re.I)
    # Block-level ends count as sentence ends (see visible_text block_breaks), so a heading
    # such as "No extra steps" cannot negate the next paragraph. 12 words is enough for
    # "Nothing we build is meant to replace professional judgement or to diagnose ...".
    WINDOW = 12
    _NEGATION = re.compile(
        r"\b(?:not|never|no|none|nothing|cannot|can't|isn't|doesn't|don't|aren't|won't|without)\b",
        re.I)

    def search(self, text):
        for m in self._RX.finditer(text):
            noun = m.group("noun").lower()
            if noun.startswith("condition") and text[:m.start("noun")].lower().endswith("in "):
                continue
            start = max(text.rfind(c, 0, m.start()) for c in ".!?") + 1
            # a negation only counts within the last WINDOW words before the verb, same sentence
            near = " ".join(text[start:m.start()].split()[-self.WINDOW:])
            if self._NEGATION.search(near):
                continue
            return m
        return None


RULES = [
    ("clinical-grade claim", re.compile(
        rf"(?:clinical|medical|hospital){SEP}*grade"
        rf"|clinically{SEP}+(?:proven|validated|tested)", re.I)),
    ("FDA claim", re.compile(
        rf"\bFDA{SEP}*(?:approv|clear|certif|regist|list|authori[sz])\w*"
        r"|\b(?:approved|cleared|certified|registered|authori[sz]ed)\s+by\s+(?:the\s+)?FDA\b"
        r"|\bFDA\s+510\(k\)", re.I)),
    ("compliance claim", re.compile(
        rf"\bHIPAA{SEP}*(?:compliant|certified)\b"
        rf"|\b(?-i:CE){SEP}*(?:certified|marked)\b"
        rf"|\bISO{SEP}*\d{{4,5}}{SEP}*certified\b", re.I)),
    ("ranking claim", re.compile(
        r"(?<![\w&])#\s?1(?![\d.,]?\d)\b"
        r"|\b(?:no\.|number)\s?(?:1|one)\b", re.I)),
    ("star rating", re.compile(
        "[\u2605\u2606\u2b50\U0001f31f\u2730\u272a\u2b51]"
        rf"|\b[1-5](?:\.\d)?{SEP}?stars?\b"
        r"|\b[1-5](?:\.\d)?\s?/\s?5\b(?![\d/])\s*(?:stars?|rating|rated)\b"
        r"|\brated\s+[1-5](?:\.\d)?\s?/\s?5\b(?![\d/])", re.I)),
    ("old address", re.compile(r"Tech\s+Hub\s+Circle", re.I)),
    ("phone number", re.compile(
        r"(?:\+\d{1,3}[\s.-]?)?\(?\b\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b"
        r"|\+\d[\d\s().\-]{7,}\d"
        r"|\btel:\S", re.I)),  # any tel: link, whatever the number format
    ("hype claim", re.compile(
        rf"\bworld{SEP}*class\b|\bbest{SEP}*in{SEP}*class\b|\bcutting{SEP}*edge\b"
        rf"|\bstate{SEP}*of{SEP}*the{SEP}*art\b|\brevolution(?:ary|i[sz]\w*)\b|\bbreakthrough\w*"
        rf"|\bgame{SEP}*chang\w*|\bguaranteed{SEP}+(?:results?|accuracy|outcomes?|safety|savings)\b|\bwe{SEP}+guarantee\b|\bguarantee[ds]?{SEP}+(?:accuracy|results?|outcomes?|safety|savings)\b|\bguaranteed{SEP}+to\b|\benterprise{SEP}*grade\b"
        rf"|\b(?:industry|market){SEP}*leading\b|\bunparalleled\b", re.I)),
    ("diagnostic claim", _Diagnostic()),
]

# Legacy redirect stubs echo the old URL in their body; those URLs cannot change.
CONTENT_ONLY = {"hype claim"}


def scan(root):
    found = []
    for f in html_files(root):
        raw = f.read_text(encoding="utf-8")
        stub = redirect_target(raw) is not None
        text = visible_text(raw, block_breaks=True) + " " + attribute_text(raw)
        for name, rx in RULES:
            if stub and name in CONTENT_ONLY:
                continue
            if rx.search(text):
                found.append((url_path(root, f), name))
    return found


def main(argv):
    if not argv:
        print("usage: check_wording.py <dist-dir>", file=sys.stderr)
        return 2
    root = Path(argv[0])
    if not root.is_dir() or not html_files(root):
        print(f"FAIL no HTML files found in {root}")
        return 1
    found = scan(root)
    for page, rule in found:
        print(f"FAIL {page}: {rule}")
    if found:
        return 1
    print(f"OK wording: {len(html_files(root))} files clean")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

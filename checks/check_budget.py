#!/usr/bin/env python3
"""Fail if the built site exceeds its size budget (uncompressed bytes).

    python3 checks/check_budget.py dist

Page weight (HTML, CSS, JS, images, fonts) has one budget. Background video under
/media/ has its own: it is fetched only after the page has rendered, and only when the
visitor has not asked for reduced motion, so it does not hold up the first paint.
Share cards under /og/journal/ are fetched only by link-preview crawlers, never by a page,
so they count against neither total; each card still has a per-file limit.
"""
import sys
from pathlib import Path

TOTAL_LIMIT = 2_000_000
FILE_LIMIT = 400_000
MEDIA_TOTAL_LIMIT = 3_000_000
MEDIA_FILE_LIMIT = 2_000_000
VIDEO_SUFFIXES = {".mp4", ".webm"}
SHARE_CARD_LIMIT = 150_000


def is_share_card(rel):
    return rel.parts[:2] == ("og", "journal") and rel.suffix.lower() == ".png"


def is_media(rel):
    return rel.parts[:1] == ("media",) and rel.suffix.lower() in VIDEO_SUFFIXES


def check(root, total_limit=TOTAL_LIMIT, file_limit=FILE_LIMIT,
          media_total_limit=MEDIA_TOTAL_LIMIT, media_file_limit=MEDIA_FILE_LIMIT):
    root = Path(root)
    files = sorted(p for p in root.rglob("*") if p.is_file())
    out = []
    cards = [p for p in files if is_share_card(p.relative_to(root))]
    page = [p for p in files if not is_media(p.relative_to(root)) and p not in cards]
    media = [p for p in files if is_media(p.relative_to(root))]
    total = sum(p.stat().st_size for p in page)
    if total > total_limit:
        out.append(f"total {total} bytes > {total_limit}")
    media_total = sum(p.stat().st_size for p in media)
    if media_total > media_total_limit:
        out.append(f"media total {media_total} bytes > {media_total_limit}")
    for p in files:
        size = p.stat().st_size
        limit = media_file_limit if p in media else SHARE_CARD_LIMIT if p in cards else file_limit
        if size > limit:
            out.append(f"file /{p.relative_to(root).as_posix()}: {size} bytes > {limit}")
    return out


def main(argv):
    if not argv:
        print("usage: check_budget.py <dist-dir>", file=sys.stderr)
        return 2
    root = Path(argv[0])
    files = [p for p in root.rglob("*") if p.is_file()] if root.is_dir() else []
    if not files:
        print(f"FAIL no files found in {root}")
        return 1
    problems = check(root)
    for x in problems:
        print(f"FAIL {x}")
    if problems:
        return 1
    media = sum(p.stat().st_size for p in files if is_media(p.relative_to(root)))
    cards = sum(p.stat().st_size for p in files if is_share_card(p.relative_to(root)))
    total = sum(p.stat().st_size for p in files) - media - cards
    print(f"OK budget: {total / 1e6:.2f} MB of {TOTAL_LIMIT / 1e6:.1f} MB; "
          f"video {media / 1e6:.2f} MB of {MEDIA_TOTAL_LIMIT / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

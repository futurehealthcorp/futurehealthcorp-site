#!/usr/bin/env python3
"""Fail if the built site exceeds its size budget (uncompressed bytes).

    python3 checks/check_budget.py dist
"""
import sys
from pathlib import Path

TOTAL_LIMIT = 2_000_000
FILE_LIMIT = 400_000


def check(root, total_limit=TOTAL_LIMIT, file_limit=FILE_LIMIT):
    root = Path(root)
    files = [p for p in root.rglob("*") if p.is_file()]
    out = []
    total = sum(p.stat().st_size for p in files)
    if total > total_limit:
        out.append(f"total {total} bytes > {total_limit}")
    for p in sorted(files):
        size = p.stat().st_size
        if size > file_limit:
            out.append(f"file /{p.relative_to(root).as_posix()}: {size} bytes > {file_limit}")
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
    total = sum(p.stat().st_size for p in files)
    print(f"OK budget: {total / 1e6:.2f} MB of {TOTAL_LIMIT / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

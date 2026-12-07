#!/usr/bin/env bash
# Run all checks, then mirror dist/ into the main-branch worktree and commit there. Does not push.
set -euo pipefail
cd "$(dirname "$0")/.."
SRC=$(pwd)
PUB="$SRC/../futurehealthcorp"

test -z "$(git status --porcelain)" || { echo "source worktree has uncommitted changes"; exit 1; }
test "$(git -C "$PUB" rev-parse --abbrev-ref HEAD)" = main || { echo "publish worktree is not on main"; exit 1; }
test -z "$(git -C "$PUB" status --porcelain)" || { echo "publish worktree is dirty"; exit 1; }

bash scripts/run_checks.sh

rsync -a --delete --exclude .git dist/ "$PUB/"
test "$(cat "$PUB/CNAME")" = "futurehealthcorp.com" || { echo "CNAME wrong"; exit 1; }
test -f "$PUB/.nojekyll" || { echo ".nojekyll missing"; exit 1; }

git -C "$PUB" add -A
git -C "$PUB" commit -q -m "Rebuild site from source $(git rev-parse --short HEAD)"
git -C "$PUB" log --oneline -1

#!/usr/bin/env bash
# Build the site and run every check. Exit non-zero on the first failure.
set -euo pipefail
cd "$(dirname "$0")/.."
npm run build
python3 -m pytest -q checks/tests
for c in check_wording check_links check_requests check_a11y check_budget; do
  python3 "checks/$c.py" dist
done
python3 checks/check_structure.py dist --faq-dir src/content/faq
python3 checks/check_seo.py dist --og-manifest scripts/og-journal.json
python3 checks/check_unlinked.py dist --repo . --history
python3 checks/screenshots.py dist checks/out/shots
bash scripts/mutate_real.sh
echo "ALL CHECKS PASSED"

#!/usr/bin/env bash
# Inject known problems into copies of the real build; every check must fail on its mutant.
# macOS only (uses BSD `sed -i ''`). Does NOT rebuild dist: run via scripts/run_checks.sh,
# or run `npm run build` first.
set -uo pipefail
cd "$(dirname "$0")/.."
test -d dist || { echo "run npm run build first"; exit 2; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
status=0

fresh() { rm -rf "$tmp/d"; cp -R dist "$tmp/d"; }
# guard FILE MARKER NAME: the mutation must really be present, else the run is meaningless.
guard() { grep -qF -- "$2" "$1" || { echo "MUTATION NOT APPLIED $3"; exit 2; }; }
# expect_fail NAME EXPECTED CMD...: KILLED only if the check exits 1 AND prints a FAIL line
# containing EXPECTED. Exit 1 with other text = WRONG FAIL; any other exit = BROKEN CHECK.
expect_fail() {
  local name=$1 expected=$2 out rc; shift 2
  out=$("$@" 2>&1); rc=$?
  if [ $rc -eq 1 ] && printf '%s\n' "$out" | grep '^FAIL' | grep -qF -- "$expected"; then
    echo "KILLED   $name"
  elif [ $rc -eq 1 ]; then
    echo "WRONG FAIL $name (expected FAIL containing: $expected)"
    printf '%s\n' "$out" | grep '^FAIL'; status=1
  else
    echo "BROKEN CHECK $name (rc=$rc)"
    printf '%s\n' "$out" | tail -5; status=1
  fi
}

fresh; sed -i '' 's#</main>#<p>Our clinical-grade sensors</p></main>#' "$tmp/d/index.html"
guard "$tmp/d/index.html" "Our clinical-grade sensors" "wording: clinical-grade on home"
expect_fail "wording: clinical-grade on home" "clinical-grade claim" python3 checks/check_wording.py "$tmp/d"

fresh; sed -i '' 's|</main>|<p>\&#9733;\&#9733;\&#9733; Great product</p></main>|' "$tmp/d/products/index.html"
guard "$tmp/d/products/index.html" "&#9733;&#9733;&#9733; Great product" "wording: star rating on products"
expect_fail "wording: star rating on products" "star rating" python3 checks/check_wording.py "$tmp/d"

fresh; sed -i '' 's#</head>#<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter"></head>#' "$tmp/d/contact/index.html"
guard "$tmp/d/contact/index.html" "fonts.googleapis.com" "requests: Google Fonts on contact"
expect_fail "requests: Google Fonts on contact" "fonts.googleapis.com" python3 checks/check_requests.py "$tmp/d"

fresh; test -f "$tmp/d/products/smart-bed/index.html" || { echo "MUTATION NOT APPLIED links: product page removed"; exit 2; }
rm "$tmp/d/products/smart-bed/index.html"
expect_fail "links: product page removed" "/products/smart-bed/" python3 checks/check_links.py "$tmp/d"

fresh; sed -i '' 's#url=/products/#url=/approach/#' "$tmp/d/solutions/index.html"
guard "$tmp/d/solutions/index.html" "url=/approach/" "links: legacy redirect points elsewhere"
expect_fail "links: legacy redirect points elsewhere" "/solutions/" python3 checks/check_links.py "$tmp/d"

fresh; sed -i '' 's#</main>#<img src="/favicon.svg"></main>#' "$tmp/d/approach/index.html"
guard "$tmp/d/approach/index.html" '<img src="/favicon.svg"></main>' "a11y: img without alt"
expect_fail "a11y: img without alt" "without alt" python3 checks/check_a11y.py "$tmp/d"

fresh
python3 - "$tmp/d" <<'PY' || { echo "MUTATION NOT APPLIED a11y: reduced-motion block removed"; exit 2; }
import glob, re, sys
changed = False
for f in glob.glob(sys.argv[1] + "/_astro/*.css"):
    s = open(f, encoding="utf-8").read()
    out, i = [], 0
    for m in re.finditer(r"@media[^{]*prefers-reduced-motion[^{]*\{", s):
        if m.start() < i:
            continue
        out.append(s[i:m.start()])
        depth, j = 1, m.end()
        while depth and j < len(s):
            depth += {"{": 1, "}": -1}.get(s[j], 0)
            j += 1
        i = j
    out.append(s[i:])
    new = "".join(out)
    if new != s:
        open(f, "w", encoding="utf-8").write(new)
        changed = True
sys.exit(0 if changed else 1)
PY
if grep -q 'prefers-reduced-motion' "$tmp"/d/_astro/*.css; then echo "MUTATION NOT APPLIED a11y: reduced-motion block removed"; exit 2; fi
expect_fail "a11y: reduced-motion block removed" "reduced motion" python3 checks/check_a11y.py "$tmp/d"

fresh; sed -i '' 's#<video #<video autoplay #' "$tmp/d/index.html"
guard "$tmp/d/index.html" "<video autoplay " "a11y: hero video autoplays"
expect_fail "a11y: hero video autoplays" "reduced motion" python3 checks/check_a11y.py "$tmp/d"

# No autoplay attribute, so only the in-browser check can see this: the hero script plays under reduce.
fresh; sed -i '' 's#(prefers-reduced-motion: no-preference)#(prefers-reduced-motion: reduce)#' "$tmp/d/index.html"
guard "$tmp/d/index.html" "(prefers-reduced-motion: reduce)" "a11y: hero script plays under reduced motion"
expect_fail "a11y: hero script plays under reduced motion" "video playing under reduced motion" python3 checks/check_a11y.py "$tmp/d"

fresh; dd if=/dev/zero of="$tmp/d/big.bin" bs=1000 count=2100 2>/dev/null
test -s "$tmp/d/big.bin" || { echo "MUTATION NOT APPLIED budget: 2.1 MB extra file"; exit 2; }
expect_fail "budget: 2.1 MB extra file" "total " python3 checks/check_budget.py "$tmp/d"

# Video has its own budget; a bloated re-encode must still be caught.
fresh; test -s "$tmp/d/media/hero-1920.mp4" || { echo "MUTATION NOT APPLIED budget: 2.1 MB hero video"; exit 2; }
dd if=/dev/zero of="$tmp/d/media/hero-1920.mp4" bs=1000 count=2100 2>/dev/null
expect_fail "budget: 2.1 MB hero video" "file /media/hero-1920.mp4" python3 checks/check_budget.py "$tmp/d"

# Sanity: the unmutated copy must pass every check, otherwise "KILLED" means nothing.
fresh
# check_requests is skipped: run_checks.sh already ran it on this identical dist, and it is slow (browser).
for c in check_wording check_links check_a11y check_budget; do
  python3 "checks/$c.py" "$tmp/d" >/dev/null 2>&1 || { echo "BASELINE FAILS $c"; status=1; }
done

[ $status -eq 0 ] && echo "OK mutations: all killed, baseline clean"
exit $status

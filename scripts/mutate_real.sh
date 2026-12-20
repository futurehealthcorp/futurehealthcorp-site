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
    if [ -n "${HIDE:-}" ]; then
      echo "WRONG FAIL $name (expected text hidden)"
      echo "($(printf '%s\n' "$out" | grep -c '^FAIL') FAIL lines hidden)"
    else
      echo "WRONG FAIL $name (expected FAIL containing: $expected)"
      printf '%s\n' "$out" | grep '^FAIL'
    fi
    status=1
  else
    echo "BROKEN CHECK $name (rc=$rc)"
    if [ -n "${HIDE:-}" ]; then
      echo "(output hidden; $(printf '%s\n' "$out" | grep -c '^FAIL') FAIL lines)"
    else
      printf '%s\n' "$out" | tail -5
    fi
    status=1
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

fresh; sed -i '' 's#url=/products/#url=/about/#' "$tmp/d/solutions/index.html"
guard "$tmp/d/solutions/index.html" "url=/about/" "links: legacy redirect points elsewhere"
expect_fail "links: legacy redirect points elsewhere" "/solutions/" python3 checks/check_links.py "$tmp/d"

fresh; sed -i '' 's#</main>#<img src="/favicon.svg"></main>#' "$tmp/d/about/index.html"
guard "$tmp/d/about/index.html" '<img src="/favicon.svg"></main>' "a11y: img without alt"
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

# Page weight is measured per page in a browser: a page that pulls in an extra 1.1 MB must fail.
fresh; head -c 1100000 /dev/zero | tr '\0' ' ' > "$tmp/d/big.js"
sed -i '' 's#</body>#<script src="/big.js"></script></body>#' "$tmp/d/about/index.html"
guard "$tmp/d/about/index.html" '<script src="/big.js"></script>' "budget: about page pulls in 1.1 MB"
expect_fail "budget: about page pulls in 1.1 MB" "page /about/: " python3 checks/check_budget.py "$tmp/d"

# Video has its own budget; a bloated re-encode must still be caught.
fresh; test -s "$tmp/d/media/hero-1920.mp4" || { echo "MUTATION NOT APPLIED budget: 2.1 MB hero video"; exit 2; }
dd if=/dev/zero of="$tmp/d/media/hero-1920.mp4" bs=1000 count=2100 2>/dev/null
expect_fail "budget: 2.1 MB hero video" "file /media/hero-1920.mp4" python3 checks/check_budget.py "$tmp/d"

fresh; sed -i '' 's#</main>#<p>Our world-class platform</p></main>#' "$tmp/d/platform/index.html"
guard "$tmp/d/platform/index.html" "Our world-class platform" "wording: hype on platform"
expect_fail "wording: hype on platform" "hype claim" python3 checks/check_wording.py "$tmp/d"

fresh; sed -i '' 's#</main>#<p>It detects heart disease early.</p></main>#' "$tmp/d/products/smart-bed/index.html"
guard "$tmp/d/products/smart-bed/index.html" "It detects heart disease early." "wording: diagnostic claim on smart bed"
expect_fail "wording: diagnostic claim on smart bed" "diagnostic claim" python3 checks/check_wording.py "$tmp/d"

fresh; sed -i '' 's#id="approach"#id="approach-gone"#' "$tmp/d/about/index.html"
guard "$tmp/d/about/index.html" 'id="approach-gone"' "links: about lost its approach anchor"
expect_fail "links: about lost its approach anchor" "/approach/: redirect anchor #approach missing on /about/" python3 checks/check_links.py "$tmp/d"

fresh; sed -i '' 's#href="/platform/"#href="/products/"#g' "$tmp/d/about/index.html"
if grep -q 'href="/platform/"' "$tmp/d/about/index.html"; then echo "MUTATION NOT APPLIED structure: platform missing from nav"; exit 2; fi
expect_fail "structure: platform missing from nav" "/about/: primary nav missing /platform/" python3 checks/check_structure.py "$tmp/d"

fresh; sed -i '' 's#</main>#<details class="faq-item" data-products="outdoor-monitoring"><summary>Q</summary></details></main>#' "$tmp/d/products/smart-bed/index.html"
guard "$tmp/d/products/smart-bed/index.html" 'data-products="outdoor-monitoring"' "structure: FAQ on the wrong product"
expect_fail "structure: FAQ on the wrong product" "/products/smart-bed/: FAQ item for outdoor-monitoring" python3 checks/check_structure.py "$tmp/d"

fresh; python3 - "$tmp/d/journal/index.html" <<'PY' || { echo "MUTATION NOT APPLIED structure: journal out of order"; exit 2; }
import re, sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
m = re.search(r'(?is)<ul\b[^>]*\bposts\b[^>]*>.*?</ul>', s)
times = list(re.finditer(r'datetime="([^"]+)"', m.group(0))) if m else []
if len(times) < 2: sys.exit(1)
last = times[-1]; start = m.start() + last.start(1); end = m.start() + last.end(1)
open(p, "w", encoding="utf-8").write(s[:start] + "2099-01-01" + s[end:])
PY
expect_fail "structure: journal out of order" "/journal/: posts not newest first" python3 checks/check_structure.py "$tmp/d"

fresh; python3 - "$tmp/d/products/smart-bed/index.html" <<'PY' || { echo "MUTATION NOT APPLIED structure: smart-bed FAQ block removed"; exit 2; }
import re, sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
new = re.sub(r'(?is)<section\b[^>]*\bfaq-block\b[^>]*>.*?</section>', '', s, count=1)
if new == s: sys.exit(1)
open(p, "w", encoding="utf-8").write(new)
PY
expect_fail "structure: smart-bed FAQ block removed" "/products/smart-bed/: 0 FAQ items, expected 3" python3 checks/check_structure.py "$tmp/d" --faq-dir src/content/faq

fresh; sed -i '' 's#</main>#<p>All four product lines are in development.</p></main>#' "$tmp/d/faq/index.html"
guard "$tmp/d/faq/index.html" "All four product lines" "structure: stale product-line count on FAQ"
expect_fail "structure: stale product-line count on FAQ" "/faq/: says 'four product lines', site has 3 product pages" python3 checks/check_structure.py "$tmp/d"

fresh; sed -i '' 's#"email":#"address":"Somewhere","email":#' "$tmp/d/index.html"
guard "$tmp/d/index.html" '"address":"Somewhere"' "seo: address in home structured data"
expect_fail "seo: address in home structured data" "/: structured data discloses 'address'" python3 checks/check_seo.py "$tmp/d"

fresh; sed -i '' 's#</main>#<details class="faq-item" data-products=""><summary>Extra?</summary></details></main>#' "$tmp/d/faq/index.html"
guard "$tmp/d/faq/index.html" '<summary>Extra?</summary>' "seo: FAQ item missing from FAQPage"
expect_fail "seo: FAQ item missing from FAQPage" "/faq/: FAQPage lists 15 questions, page shows 16" python3 checks/check_seo.py "$tmp/d"

fresh; card=$(ls "$tmp"/d/og/journal/*.jpg 2>/dev/null | head -1)
test -n "$card" || { echo "MUTATION NOT APPLIED seo: share card missing"; exit 2; }
nid=$(basename "$card" .jpg); rm "$card"
expect_fail "seo: share card missing" "/journal/$nid/: og:image /og/journal/$nid.jpg missing from the build" python3 checks/check_seo.py "$tmp/d"

fresh; python3 - "$tmp/d/journal/rss.xml" <<'PY2' || { echo "MUTATION NOT APPLIED seo: feed misses a note"; exit 2; }
import re, sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
new = re.sub(r'(?s)\s*<item>.*?</item>', '', s, count=1)
if new == s: sys.exit(1)
open(p, "w", encoding="utf-8").write(new)
PY2
expect_fail "seo: feed misses a note" "items, /journal/ lists" python3 checks/check_seo.py "$tmp/d"

fresh; python3 - "$tmp/d/products/smart-bed/index.html" <<'PY' || { echo "MUTATION NOT APPLIED structure: product journal list misses a note"; exit 2; }
import re, sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
m = re.search(r'(?is)<section\b[^>]*\bid="journal"[^>]*>.*?</section>', s)
if not m: sys.exit(1)
block = re.sub(r'(?is)<li\b[^>]*>.*?</li>', '', m.group(0), count=1)
if block == m.group(0): sys.exit(1)
open(p, "w", encoding="utf-8").write(s[:m.start()] + block + s[m.end():])
PY
expect_fail "structure: product journal list misses a note" "/products/smart-bed/: From the journal lists" python3 checks/check_structure.py "$tmp/d"

fresh; f="$tmp/d/journal/2026-12-17-why-we-start-with-the-signal/index.html"
guard "$f" 'class="newer"' "structure: newer and older swapped"
guard "$f" 'class="older"' "structure: newer and older swapped"
sed -i '' 's#class="newer"#class="TMPX"#; s#class="older"#class="newer"#; s#class="TMPX"#class="older"#' "$f"
expect_fail "structure: newer and older swapped" "/journal/2026-12-17-why-we-start-with-the-signal/: newer link" python3 checks/check_structure.py "$tmp/d"

fresh; python3 - "$tmp/d/journal/index.html" <<'PY' || { echo "MUTATION NOT APPLIED seo: journal lost its RSS link"; exit 2; }
import re, sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
new, n = re.subn(r'(?is)(<a\b[^>]*\bhref=")/journal/rss\.xml(")', r'\1/journal/\2', s)
if n == 0: sys.exit(1)
open(p, "w", encoding="utf-8").write(new)
PY
expect_fail "seo: journal lost its RSS link" "/journal/: no visible link to /journal/rss.xml" python3 checks/check_seo.py "$tmp/d"

fresh; python3 - "$tmp/d/journal/2026-12-18-one-sentence-not-a-dashboard/index.html" <<'PY' || { echo "MUTATION NOT APPLIED a11y: article diagram without label"; exit 2; }
import re, sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
new, n = re.subn(r'(?is)(<div\b[^>]*\brole="img"[^>]*?)\s+aria-label="[^"]*"', r'\1', s, count=1)
if n == 0: sys.exit(1)
open(p, "w", encoding="utf-8").write(new)
PY
expect_fail "a11y: article diagram without label" "<div role=img> without aria-label" python3 checks/check_a11y.py "$tmp/d"

fresh; sed -i '' 's#</main>#<nav><a href="/" style="display:block;width:20px;height:20px;overflow:hidden">Tiny</a></nav></main>#' "$tmp/d/about/index.html"
guard "$tmp/d/about/index.html" '>Tiny</a></nav></main>' "a11y: small tap target on about"
expect_fail "a11y: small tap target on about" '/about/: tap target a "Tiny" is 20x20px' python3 checks/check_a11y.py "$tmp/d"

fresh; sed -i '' 's#</main>#<p style="font-size:10px">Tiny print</p></main>#' "$tmp/d/platform/index.html"
guard "$tmp/d/platform/index.html" '>Tiny print</p></main>' "a11y: tiny text on platform"
expect_fail "a11y: tiny text on platform" '/platform/: text "Tiny print" is 10px' python3 checks/check_a11y.py "$tmp/d"

fresh; python3 - "$tmp/d/products/smart-bed/index.html" <<'PY' || { echo "MUTATION NOT APPLIED a11y: scene photo lost its label"; exit 2; }
import re, sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
m = re.search(r'(?is)<section\b[^>]*\bscenes\b[^>]*>.*?</section>', s)
if not m: sys.exit(1)
block, n = re.subn(r'\sdata-image-note="[^"]*"', '', m.group(0), count=1)
if n == 0: sys.exit(1)
open(p, "w", encoding="utf-8").write(s[:m.start()] + block + s[m.end():])
PY
expect_fail "a11y: scene photo lost its label" "/products/smart-bed/: image bed-" python3 checks/check_a11y.py "$tmp/d"

fresh; m="$tmp/manifest.json"; python3 - scripts/og-journal.json "$m" <<'PY' || { echo "MUTATION NOT APPLIED seo: share card from an old cover"; exit 2; }
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
k = "2026-12-18-one-sentence-not-a-dashboard"
if k not in d: sys.exit(1)
d[k]["cover"] = "cover-old"
json.dump(d, open(sys.argv[2], "w", encoding="utf-8"))
PY
expect_fail "seo: share card from an old cover" "/journal/2026-12-18-one-sentence-not-a-dashboard/: share card is stale" python3 checks/check_seo.py "$tmp/d" --og-manifest "$m"

# Unlinked mutants read their terms from the private terms file, so no term is ever written into this repo.
sites=$(cd .. && pwd)
TERMS=${FH_UNLINKED_TERMS:-"$sites/private/fhc-unlinked-terms.txt"}
test -s "$TERMS" || { echo "MUTATION NOT APPLIED unlinked: terms file missing"; exit 2; }
norm() { tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'; }
name=$(norm < "$TERMS" | grep -v -e '^#' -e '^re:' -e '^$' | head -1)           # first phrase
key=$(norm < "$TERMS" | grep -E '^[0-9a-f]{8}-[0-9a-f]{4}-' | head -1)         # the other site's form key
{ test -n "$name" && test -n "$key"; } || { echo "MUTATION NOT APPLIED unlinked: terms file lacks a phrase or a key"; exit 2; }
fresh; python3 - "$tmp/d/contact/index.html" "$name" <<'PY'
import sys; p, t = sys.argv[1], sys.argv[2].title()
s = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(s.replace("</main>", f"<p>Part of the {t} family</p></main>", 1))
PY
grep -qiF -- "$name" "$tmp/d/contact/index.html" || { echo "MUTATION NOT APPLIED unlinked: other site named on contact"; exit 2; }
HIDE=1 expect_fail "unlinked: other site named on contact" "/contact/index.html: $name" python3 checks/check_unlinked.py "$tmp/d"

fresh; js=$(ls "$tmp"/d/_astro/*.js 2>/dev/null | head -1)
if [ -z "$js" ]; then js="$tmp/d/_astro/extra.js"; mkdir -p "$tmp/d/_astro"; fi
printf '\nconst k="%s";\n' "$key" >> "$js"
grep -qF -- "$key" "$js" || { echo "MUTATION NOT APPLIED unlinked: other site's form key in JS"; exit 2; }
HIDE=1 expect_fail "unlinked: other site's form key in JS" "$key" python3 checks/check_unlinked.py "$tmp/d"

# Sanity: the unmutated copy must pass every check, otherwise "KILLED" means nothing.
fresh
# check_requests is skipped: run_checks.sh already ran it on this identical dist, and it is slow (browser).
for c in check_wording check_links check_a11y check_budget check_unlinked; do
  python3 "checks/$c.py" "$tmp/d" >/dev/null 2>&1 || { echo "BASELINE FAILS $c"; status=1; }
done
python3 checks/check_structure.py "$tmp/d" --faq-dir src/content/faq >/dev/null 2>&1 || { echo "BASELINE FAILS check_structure"; status=1; }
python3 checks/check_seo.py "$tmp/d" --og-manifest scripts/og-journal.json >/dev/null 2>&1 || { echo "BASELINE FAILS check_seo"; status=1; }

[ $status -eq 0 ] && echo "OK mutations: all killed, baseline clean"
exit $status

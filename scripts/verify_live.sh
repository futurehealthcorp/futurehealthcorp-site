#!/usr/bin/env bash
# Post-deploy checks against the live site.
set -uo pipefail
cd "$(dirname "$0")/.."
D=futurehealthcorp.com
fail=0
ok()  { echo "OK   $*"; }
bad() { echo "FAIL $*"; fail=1; }
# Read the whole page before matching: with pipefail, `curl | grep -q` fails (curl exit 23)
# whenever grep stops early on a page larger than one pipe buffer.
has() { local body; body=$(curl -s "$1"); grep -q -- "$2" <<<"$body"; }

for p in / /products/ /products/carefusion-ai/ /products/smart-bed/ /products/outdoor-monitoring/ /platform/ /about/ /faq/ /careers/ /journal/ /contact/ /privacy/ /sitemap-index.xml /robots.txt; do
  c=$(curl -s -o /dev/null -w '%{http_code}' "https://$D$p")
  [ "$c" = 200 ] && ok "$p 200" || bad "$p -> $c"
done

for u in "http://$D/" "http://www.$D/" "https://www.$D/"; do
  loc=$(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' "$u")
  [ "$loc" = "301 https://$D/" ] && ok "$u -> https://$D/" || bad "$u -> $loc"
done

for old in $(python3 -c "import json;print(' '.join(json.load(open('redirects.json'))))"); do
  body=$(curl -s "https://$D$old/")
  grep -q 'http-equiv="refresh"' <<<"$body" && ok "$old/ redirect stub" || bad "$old/ no redirect stub"
done

grep -q 'http://' <(curl -s "https://$D/" | grep -oE '(src|href)="http://[^"]*"') && bad "mixed content on home" || ok "no http:// assets on home"

exp=$(echo | openssl s_client -servername $D -connect $D:443 2>/dev/null | openssl x509 -noout -enddate | cut -d= -f2)
[ -n "$exp" ] && ok "certificate valid until $exp" || bad "certificate unreadable"

has "https://$D/" "fully connected" && ok "new home page is live" || bad "home page is not the new build yet"

has "https://$D/approach/" 'url=/about/#approach' && ok "/approach/ -> /about/#approach" || bad "/approach/ does not redirect to /about/#approach"

# Search and sharing: feed, a share card, Search Console token on the home page.
has "https://$D/journal/rss.xml" '<rss version="2.0"' && ok "/journal/rss.xml is a feed" || bad "/journal/rss.xml missing or not RSS"
card=$(curl -s "https://$D/journal/" | grep -oE '/journal/[0-9][^/"]*/' | head -1)
c=$(curl -s -o /dev/null -w '%{http_code}' "https://$D/og${card%/}.jpg")
[ -n "$card" ] && [ "$c" = 200 ] && ok "share card /og${card%/}.jpg 200" || bad "share card for ${card:-(no note)} -> $c"
has "https://$D/" 'name="google-site-verification"' && ok "Search Console token on home" || bad "Search Console token missing on home"

# Live pages must carry no trace of the other site. Terms are read from the private file by check_unlinked.
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
for p in / /about/ /platform/ /faq/ /careers/ /contact/ /privacy/ /products/carefusion-ai/ /products/smart-bed/ /products/outdoor-monitoring/ /journal/; do curl -s "https://$D$p" > "$d/$(echo "$p" | tr / _).html"; done
python3 checks/check_unlinked.py "$d" >/dev/null && ok "live pages carry no traces" || bad "live pages carry traces (run check_unlinked on a saved copy)"

exit $fail

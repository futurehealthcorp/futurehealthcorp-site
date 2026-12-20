"""Render share cards (1200x630) from HTML. Offline: uses the local Inter font.

    python3 scripts/make_og.py            # public/og.png and one card per published journal note
    python3 scripts/make_og.py --journal  # only the journal cards

Journal cards go to public/og/journal/<id>.jpg: the note's cover photo with a title band.
scripts/og-journal.json records the title and cover each card was drawn with; check_seo.py
fails the build when a note has no card or a stale one.
"""
import html as htmllib, json, pathlib, re, sys, tempfile
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parent.parent
font = root / 'node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2'
mark = (root / 'src/assets/brand/mark-reversed.png').as_uri()
word = (root / 'src/assets/brand/wordmark-reversed.png').as_uri()

def card(title, label=None, size=72):
    label_html = f'<div class="label">{htmllib.escape(label)}</div>' if label else ''
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'InterLocal'; src: url('file://{font}') format('woff2'); font-weight: 100 900; }}
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: 1200px; height: 630px; background: #152F43; font-family: 'InterLocal', sans-serif; position: relative; overflow: hidden; }}
img {{ position: absolute; }}
svg {{ position: absolute; left: 150px; top: 210px; }}
.label {{ position: absolute; left: 72px; top: 300px; font-size: 26px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: #4FD1A5; }}
h1 {{ position: absolute; left: 72px; top: 350px; width: 1056px; font-size: {size}px; font-weight: 500; letter-spacing: -0.03em; line-height: 1.05; color: #FFFFFF; }}
.url {{ position: absolute; left: 72px; bottom: 56px; font-size: 24px; color: #B4C3CC; }}
</style></head><body>
<img src="{mark}" style="left:72px;top:56px;height:96px"><img src="{word}" style="left:208px;top:82px;height:44px">
<svg width="900" height="100" viewBox="0 0 900 100"><path d="M0 50 H330 L350 50 L366 14 L384 82 L402 30 L416 50 H600 L614 50 L624 38 L634 50 H900" fill="none" stroke="#4FD1A5" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></svg>
{label_html}<h1>{htmllib.escape(title)}</h1>
<div class="url">futurehealthcorp.com</div>
</body></html>"""



def photo_card(title, cover, size=64):
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'InterLocal'; src: url('file://{font}') format('woff2'); font-weight: 100 900; }}
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: 1200px; height: 630px; font-family: 'InterLocal', sans-serif; position: relative; overflow: hidden;
  background: #152F43 url('{cover.as_uri()}') center / cover no-repeat; }}
.band {{ position: absolute; left: 0; right: 0; bottom: 0; padding: 32px 72px 40px; background: rgba(21, 47, 67, 0.9); }}
.label {{ font-size: 24px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: #4FD1A5; }}
h1 {{ margin-top: 10px; font-size: {size}px; font-weight: 500; letter-spacing: -0.03em; line-height: 1.05; color: #FFFFFF; }}
.url {{ margin-top: 16px; font-size: 22px; color: #B4C3CC; }}
.brand {{ position: absolute; left: 72px; top: 48px; display: flex; gap: 14px; align-items: center;
  background: rgba(21, 47, 67, 0.9); padding: 14px 20px; border-radius: 10px; }}
</style></head><body>
<div class="brand"><img src="{mark}" style="height:52px"><img src="{word}" style="height:24px"></div>
<div class="band"><div class="label">Journal</div><h1>{htmllib.escape(title)}</h1><div class="url">futurehealthcorp.com</div></div>
</body></html>"""


def published_notes():
    """(id, title, cover path) of every journal note that is not a draft, read from the frontmatter."""
    out = []
    for f in sorted((root / 'src/content/journal').glob('*.md')):
        fm = f.read_text(encoding='utf-8').split('---')[1]
        if re.search(r'(?m)^draft:\s*true\s*$', fm):
            continue
        t = re.search(r'(?m)^title:\s*(.+?)\s*$', fm).group(1)
        c = re.search(r'(?m)^cover:\s*(.+?)\s*$', fm)
        cover = (f.parent / c.group(1)).resolve() if c else None
        out.append((f.stem, json.loads(t) if t.startswith('"') else t, cover))
    return out


def render(jobs):
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 1200, 'height': 630})
        tmp = pathlib.Path(tempfile.mkdtemp()) / 'card.html'
        for doc, out in jobs:
            out.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(doc)
            pg.goto(tmp.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(300)
            if out.suffix == '.jpg':
                # Detailed photos compress worse; step quality down until the card fits its budget.
                for q in (80, 72, 65, 58):
                    pg.screenshot(path=str(out), type='jpeg', quality=q)
                    if out.stat().st_size <= 150_000:
                        break
            else:
                pg.screenshot(path=str(out))
            print(out)
        b.close()


jobs = []
if '--journal' not in sys.argv:
    jobs.append((card('Your health, fully connected.'), root / 'public/og.png'))
notes = published_notes()
for nid, title, cover in notes:
    if cover is None:
        raise SystemExit(f'{nid}: published note has no cover')
    # Long titles get a smaller size so they stay on one or two lines above the band.
    jobs.append((photo_card(title, cover, 64 if len(title) <= 34 else 54), root / f'public/og/journal/{nid}.jpg'))
render(jobs)
(root / 'scripts/og-journal.json').write_text(
    json.dumps({nid: {'title': title, 'cover': cover.stem} for nid, title, cover in notes},
               indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

"""Render public/og.png (1200x630) from an HTML card. Offline: uses the local Inter font."""
import pathlib, tempfile
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parent.parent
font = root / 'node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2'
out = root / 'public/og.png'
mark = (root / 'src/assets/brand/mark-reversed.png').as_uri()
word = (root / 'src/assets/brand/wordmark-reversed.png').as_uri()

html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'InterLocal'; src: url('file://{font}') format('woff2'); font-weight: 100 900; }}
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: 1200px; height: 630px; background: #152F43; font-family: 'InterLocal', sans-serif; position: relative; overflow: hidden; }}
img {{ position: absolute; }}
svg {{ position: absolute; left: 150px; top: 210px; }}
h1 {{ position: absolute; left: 72px; top: 350px; width: 1056px; font-size: 72px; font-weight: 500; letter-spacing: -0.03em; line-height: 1.05; color: #FFFFFF; }}
.url {{ position: absolute; left: 72px; bottom: 56px; font-size: 24px; color: #B4C3CC; }}
</style></head><body>
<img src="{mark}" style="left:72px;top:56px;height:96px"><img src="{word}" style="left:208px;top:82px;height:44px">
<svg width="900" height="100" viewBox="0 0 900 100"><path d="M0 50 H330 L350 50 L366 14 L384 82 L402 30 L416 50 H600 L614 50 L624 38 L634 50 H900" fill="none" stroke="#4FD1A5" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></svg>
<h1>Your health, fully connected.</h1>
<div class="url">futurehealthcorp.com</div>
</body></html>"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1200, 'height': 630})
    tmp = pathlib.Path(tempfile.mkdtemp()) / 'card.html'
    tmp.write_text(html)
    pg.goto(tmp.as_uri())
    pg.evaluate("document.fonts.ready.then(() => document.fonts.check(\"500 72px InterLocal\"))")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(out))
    b.close()
print(out)

"""Render public/og.png (1200x630) from an HTML card. Offline: uses the local Inter font."""
import pathlib, tempfile
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parent.parent
font = root / 'node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2'
out = root / 'public/og.png'

html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'InterLocal'; src: url('file://{font}') format('woff2'); font-weight: 100 900; }}
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: 1200px; height: 630px; background: #F7FAFA; font-family: 'InterLocal', sans-serif; position: relative; overflow: hidden; }}
.brand {{ position: absolute; left: 72px; top: 64px; font-size: 22px; font-weight: 600; letter-spacing: 0.12em; text-transform: uppercase; color: #10302F; }}
svg {{ position: absolute; left: 150px; top: 130px; }}
h1 {{ position: absolute; left: 72px; top: 330px; width: 1056px; font-size: 72px; font-weight: 500; letter-spacing: -0.03em; line-height: 1.05; color: #10302F; }}
.url {{ position: absolute; left: 72px; bottom: 56px; font-size: 24px; color: #4A6463; }}
</style></head><body>
<div class="brand">Future Health</div>
<svg width="900" height="100" viewBox="0 0 900 100"><path d="M0 50 H330 L350 50 L366 14 L384 82 L402 30 L416 50 H600 L614 50 L624 38 L634 50 H900" fill="none" stroke="#0FA3A3" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></svg>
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

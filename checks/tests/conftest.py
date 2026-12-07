import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

CLEAN_PAGE = """<!doctype html><html lang="en"><head><title>Future Health</title>
<style>.x{color:#10302F}</style></head><body>
<h1>Your health, fully connected.</h1><p>Designed for clinical settings.</p>
<a href="/products/">Products</a><img src="/a.svg" alt="Diagram">
<script>var x = "clinical-grade";</script></body></html>"""

REDIRECT_PAGE = """<!doctype html><title>Redirecting to: /products/</title>
<meta http-equiv="refresh" content="0;url=/products/"><meta name="robots" content="noindex">
<link rel="canonical" href="https://futurehealthcorp.com/products/"></body>"""


@pytest.fixture
def site(tmp_path):
    """A minimal built site: home, products page, one redirect stub, one asset."""
    (tmp_path / "products").mkdir()
    (tmp_path / "solutions").mkdir()
    (tmp_path / "index.html").write_text(CLEAN_PAGE, encoding="utf-8")
    (tmp_path / "products" / "index.html").write_text(CLEAN_PAGE, encoding="utf-8")
    (tmp_path / "solutions" / "index.html").write_text(REDIRECT_PAGE, encoding="utf-8")
    (tmp_path / "a.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")
    return tmp_path


def inject(site_dir, html_fragment, page="index.html"):
    """Insert a fragment just before </body> of a page."""
    p = Path(site_dir) / page
    p.write_text(p.read_text(encoding="utf-8").replace("</body>", html_fragment + "</body>"), encoding="utf-8")


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: runs real Astro builds in a temp copy of the project")

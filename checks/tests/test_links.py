import json

from check_links import check
from conftest import inject


def write_redirects(tmp_path, mapping):
    p = tmp_path.parent / f"{tmp_path.name}-redirects.json"
    p.write_text(json.dumps(mapping), encoding="utf-8")
    return p


def test_clean_site_passes(site, tmp_path):
    assert check(site, write_redirects(tmp_path, {"/solutions": "/products/"})) == []


def test_missing_internal_page_fails(site, tmp_path):
    inject(site, '<a href="/approach/">Approach</a>')
    problems = check(site, write_redirects(tmp_path, {"/solutions": "/products/"}))
    assert problems == ["/: broken link /approach/"]


def test_missing_asset_fails(site, tmp_path):
    inject(site, '<img src="/_astro/missing.webp" alt="x">')
    assert check(site, write_redirects(tmp_path, {"/solutions": "/products/"})) == ["/: broken link /_astro/missing.webp"]


def test_srcset_candidates_are_checked(site, tmp_path):
    inject(site, '<img src="/a.svg" srcset="/a.svg 1x, /b.svg 2x" alt="x">')
    assert check(site, write_redirects(tmp_path, {"/solutions": "/products/"})) == ["/: broken link /b.svg"]


def test_fragments_queries_mailto_and_external_links_are_ignored_or_stripped(site, tmp_path):
    inject(site, '<a href="/products/#x">a</a><a href="/products/?q=1">b</a>'
                 '<a href="mailto:a@b.c">c</a><a href="https://example.org/">d</a><a href="#top">e</a>')
    assert check(site, write_redirects(tmp_path, {"/solutions": "/products/"})) == []


def test_redirect_with_wrong_target_fails(site, tmp_path):
    problems = check(site, write_redirects(tmp_path, {"/solutions": "/approach/"}))
    assert "/solutions/: redirects to /products/, expected /approach/" in problems


def test_redirect_stub_missing_fails(site, tmp_path):
    problems = check(site, write_redirects(tmp_path, {"/solutions": "/products/", "/wellness": "/products/"}))
    assert problems == ["/wellness/: redirect page missing"]


def test_redirect_target_must_exist(site, tmp_path):
    (site / "products" / "index.html").unlink()
    problems = check(site, write_redirects(tmp_path, {"/solutions": "/products/"}))
    assert "/solutions/: redirect target /products/ does not exist" in problems

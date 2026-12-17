import json

from check_links import check
from conftest import REDIRECT_PAGE, inject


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


def _anchor_case(site, tmp_path, fragment_html, page="products/index.html"):
    _stub(site, "/approach", "/products/#approach")
    inject(site, fragment_html, page=page)
    rd = write_redirects(tmp_path, {"/solutions": "/products/", "/approach": "/products/#approach"})
    return check(site, rd)


MISSING = ["/approach/: redirect anchor #approach missing on /products/"]


def test_anchor_id_only_in_a_comment_is_missing(site, tmp_path):
    assert _anchor_case(site, tmp_path, '<!-- <section id="approach"></section> -->') == MISSING


def test_anchor_id_only_in_a_script_is_missing(site, tmp_path):
    assert _anchor_case(site, tmp_path, "<script>var h='<i id=\"approach\">';</script>") == MISSING


def test_anchor_id_attribute_name_is_case_insensitive(site, tmp_path):
    assert _anchor_case(site, tmp_path, '<section ID="approach"></section>') == []


def test_anchor_on_a_non_page_target_is_reported(site, tmp_path):
    _stub(site, "/approach", "/a.svg#x")
    rd = write_redirects(tmp_path, {"/solutions": "/products/", "/approach": "/a.svg#x"})
    assert check(site, rd) == ["/approach/: cannot check anchor #x: /a.svg is not a page"]


# --- hardening ---------------------------------------------------------------
from check_links import main  # noqa: E402

RD = {"/solutions": "/products/"}


def run(site, tmp_path):
    return check(site, write_redirects(tmp_path, RD))


def test_main_empty_dir_fails(tmp_path, capsys):
    d = tmp_path / "empty"
    d.mkdir()
    assert main([str(d)]) == 1
    assert "FAIL no HTML files found in" in capsys.readouterr().out


def test_main_missing_dir_fails(tmp_path, capsys):
    assert main([str(tmp_path / "nope")]) == 1
    assert "FAIL no HTML files found in" in capsys.readouterr().out


def test_main_usage_exit_2(capsys):
    assert main([]) == 2
    assert "usage" in capsys.readouterr().err


def test_main_bad_redirects_json_is_a_fail_line(site, tmp_path, capsys):
    bad = tmp_path.parent / "bad.json"
    bad.write_text("{nope", encoding="utf-8")
    assert main([str(site), str(bad)]) == 1
    assert "FAIL" in capsys.readouterr().out
    assert main([str(site), str(tmp_path / "absent.json")]) == 1
    assert "FAIL" in capsys.readouterr().out


def test_unquoted_src_is_checked(site, tmp_path):
    inject(site, "<img src=/nq.png alt=x>")
    assert run(site, tmp_path) == ["/: broken link /nq.png"]


def test_uppercase_attribute_name_is_checked(site, tmp_path):
    inject(site, '<A HREF="/missing/">x</A>')
    assert run(site, tmp_path) == ["/: broken link /missing/"]


def test_script_body_is_not_scanned(site, tmp_path):
    inject(site, "<script>var s = '<a href=\"/ghost/\">';</script>")
    assert run(site, tmp_path) == []


def test_protocol_relative_ignored(site, tmp_path):
    inject(site, '<script src="//cdn.example/x.js"></script>')
    assert run(site, tmp_path) == []


def test_relative_link_fails(site, tmp_path):
    inject(site, '<a href="products/">p</a>')
    assert run(site, tmp_path) == ["/: relative link products/ (use a root-relative path)"]


def test_special_schemes_not_relative(site, tmp_path):
    inject(site, '<a href="tel:+1">t</a><a href="data:text/plain,x">d</a><a href="javascript:void(0)">j</a>')
    assert run(site, tmp_path) == []


def test_own_domain_og_image_checked(site, tmp_path):
    (site / "CNAME").write_text("futurehealthcorp.com\n", encoding="utf-8")
    inject(site, '<meta property="og:image" content="https://futurehealthcorp.com/og.png">')
    assert run(site, tmp_path) == ["/: broken link /og.png"]


def test_own_domain_existing_resolves(site, tmp_path):
    (site / "CNAME").write_text("futurehealthcorp.com\n", encoding="utf-8")
    inject(site, '<link rel="canonical" href="http://futurehealthcorp.com/products/">')
    assert run(site, tmp_path) == []


def test_sitemap_loc_checked(site, tmp_path):
    (site / "CNAME").write_text("futurehealthcorp.com\n", encoding="utf-8")
    (site / "sitemap-0.xml").write_text(
        "<urlset><url><loc>https://futurehealthcorp.com/products/</loc></url>"
        "<url><loc>https://futurehealthcorp.com/gone/</loc></url></urlset>", encoding="utf-8")
    assert run(site, tmp_path) == ["sitemap: missing page /gone/"]


def test_css_url_checked(site, tmp_path):
    (site / "s.css").write_text(
        "@font-face{src:url(/fonts/missing.woff2)}a{background:url('data:image/png;base64,AAA')}"
        "b{background:url(\"/a.svg\")}", encoding="utf-8")
    assert run(site, tmp_path) == ["s.css: broken url /fonts/missing.woff2"]


def test_percent_encoded_path_resolves(site, tmp_path):
    inject(site, '<a href="/%70roducts/">p</a>')
    assert run(site, tmp_path) == []


def test_path_escaping_root_fails(site, tmp_path):
    inject(site, '<a href="/products/../../etc/passwd">p</a>')
    assert run(site, tmp_path) == ["/: broken link /products/../../etc/passwd"]


def test_wrong_case_fails(site, tmp_path):
    inject(site, '<a href="/Products/">p</a>')
    assert run(site, tmp_path) == ["/: broken link /Products/"]


def test_file_path_without_slash_resolves(site, tmp_path):
    inject(site, '<img src="/a.svg" alt="x">')
    assert run(site, tmp_path) == []


def test_srcset_extra_spaces(site, tmp_path):
    inject(site, '<img src="/a.svg" srcset=" /a.svg 1x ,  /b.svg 2x " alt="x">')
    assert run(site, tmp_path) == ["/: broken link /b.svg"]


def _stub(site, old, target):
    d = site / old.strip("/")
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(REDIRECT_PAGE.replace("/products/", target), encoding="utf-8")


def test_redirect_anchor_missing_on_target_fails(site, tmp_path):
    _stub(site, "/approach", "/products/#approach")
    rd = write_redirects(tmp_path, {"/solutions": "/products/", "/approach": "/products/#approach"})
    assert check(site, rd) == ["/approach/: redirect anchor #approach missing on /products/"]


def test_redirect_anchor_present_passes(site, tmp_path):
    _stub(site, "/approach", "/products/#approach")
    inject(site, '<section id="approach"></section>', page="products/index.html")
    rd = write_redirects(tmp_path, {"/solutions": "/products/", "/approach": "/products/#approach"})
    assert check(site, rd) == []


def test_redirect_anchor_needs_an_exact_id(site, tmp_path):
    _stub(site, "/approach", "/products/#approach")
    inject(site, '<section id="approach-old"></section><p>approach</p>', page="products/index.html")
    rd = write_redirects(tmp_path, {"/solutions": "/products/", "/approach": "/products/#approach"})
    assert check(site, rd) == ["/approach/: redirect anchor #approach missing on /products/"]

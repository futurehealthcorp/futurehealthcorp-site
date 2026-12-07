import inspect
from check_requests import check, classify_navigation, main, static_problems
import check_requests
import pytest
from conftest import inject

FAST = dict(settle_ms=200, viewports=[(1440, 900)])


@pytest.fixture
def one_page(site):
    import shutil
    shutil.rmtree(site / "products")
    return site


def test_clean_site_makes_no_external_requests(one_page):
    assert check(one_page, **FAST) == []


def test_google_fonts_stylesheet_is_caught(one_page):
    inject(one_page, '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter">')
    assert check(one_page, **FAST) == ["/: fonts.googleapis.com"]


def test_external_script_on_a_subpage_is_caught(site):
    inject(site, '<script src="https://www.googletagmanager.com/gtag/js"></script>', page="products/index.html")
    assert check(site, **FAST) == ["/products/: www.googletagmanager.com"]


def test_allowed_host_is_not_reported(one_page):
    inject(one_page, '<img src="https://api.web3forms.com/pixel.gif" alt="">')
    assert check(one_page, **FAST) == []


def test_main_fails_on_missing_dist(tmp_path, capsys):
    assert main([str(tmp_path / "nope")]) == 1
    assert "FAIL no HTML files found in" in capsys.readouterr().out


def test_main_fails_on_empty_dist(tmp_path, capsys):
    assert main([str(tmp_path)]) == 1
    assert "FAIL no HTML files found in" in capsys.readouterr().out


def test_main_without_argument_prints_usage(capsys):
    assert main([]) == 2
    assert "usage" in capsys.readouterr().err


def test_main_reports_failure_for_external_request(site, capsys):
    inject(site, '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter">')
    assert main([str(site)]) == 1
    assert "FAIL external request /: fonts.googleapis.com" in capsys.readouterr().out


def test_preconnect_hint_is_caught_statically(site):
    inject(site, '<link rel="preconnect" href="https://cdn.example.test">')
    assert static_problems(site) == ["/: cdn.example.test (static)"]


def test_plain_anchor_links_are_not_resources(one_page):
    inject(one_page, '<a href="https://web3forms.com/privacy">Privacy</a>')
    assert static_problems(one_page) == []
    assert check(one_page, **FAST) == []


def test_canonical_and_alternate_links_are_ignored(site):
    inject(site, '<link rel="canonical" href="https://other.example.test/">'
                 '<link rel="alternate" href="https://other.example.test/feed">')
    assert static_problems(site) == []


def test_own_domain_from_cname_is_allowed(site):
    (site / "CNAME").write_text("www.example.test\n")
    inject(site, '<img src="https://www.example.test/a.png" alt="">')
    assert static_problems(site) == []


def test_protocol_relative_and_srcset_are_caught(site):
    inject(site, '<img src="/a.svg" srcset="//cdn.example.test/a.png 2x" alt="">')
    assert static_problems(site) == ["/: cdn.example.test (static)"]


def test_inline_style_url_is_caught_statically(site):
    inject(site, '<div style="background:url(https://cdn.example.test/b.png)"></div>')
    assert static_problems(site) == ["/: cdn.example.test (static)"]


def test_external_url_in_css_file_is_reported(site):
    (site / "app.css").write_text("@font-face{src:url('https://fonts.googleapis.com/f.woff2')}")
    assert static_problems(site) == ["/app.css: fonts.googleapis.com (static)"]


def test_data_image_is_fine(one_page):
    inject(one_page, '<img src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" alt="">')
    assert static_problems(one_page) == []
    assert check(one_page, **FAST) == []


def test_lazy_image_far_below_the_fold_is_caught(one_page):
    inject(one_page, '<div style="height:20000px"></div>'
                     '<img loading="lazy" src="https://cdn.example.test/x.png" alt="">')
    assert check(one_page, **FAST) == ["/: cdn.example.test"]


def test_request_triggered_only_by_scrolling_is_caught(one_page):
    inject(one_page, '<div style="height:5000px"></div><script>'
                     'addEventListener("scroll",()=>fetch("https://cdn.example.test/s").catch(()=>{}),{once:true})'
                     '</script>')
    assert check(one_page, **FAST) == ["/: cdn.example.test"]


def test_late_request_after_a_delay_is_caught(one_page):
    inject(one_page, '<script>setTimeout(()=>fetch("https://cdn.example.test/late").catch(()=>{}),1000)</script>')
    assert check(one_page, settle_ms=1500, viewports=[(1440, 900)]) == ["/: cdn.example.test"]


def test_mobile_only_media_query_background_is_reported(one_page):
    inject(one_page, '<style>@media (max-width:600px){h1{background:url(https://cdn.example.test/m.png)}}</style>')
    assert check(one_page, settle_ms=200, viewports=check_requests.VIEWPORTS) == ["/: cdn.example.test"]
    assert check(one_page, **FAST) == []


def test_rel_me_link_is_not_a_resource(site):
    inject(site, '<link rel="me" href="https://social.example.test/u">')
    assert static_problems(site) == []


def test_alternate_stylesheet_is_a_resource(site):
    inject(site, '<link rel="alternate stylesheet" href="https://cdn.example.test/a.css">')
    assert static_problems(site) == ["/: cdn.example.test (static)"]


def test_url_in_inline_style_block_is_caught_statically(site):
    inject(site, '<style>h1{background:url("https://cdn.example.test/h.png")}</style>')
    assert static_problems(site) == ["/: cdn.example.test (static)"]


def test_own_domain_requests_are_not_reported_in_browser_pass(one_page):
    (one_page / "CNAME").write_text("www.example.test\n")
    inject(one_page, '<img src="https://example.test/a.png" alt=""><img src="https://www.example.test/b.png" alt="">')
    assert check(one_page, **FAST) == []


def test_failed_navigation_is_reported(one_page, monkeypatch):
    real = check_requests.content_pages
    monkeypatch.setattr(check_requests, "content_pages", lambda r: real(r) + [r / "ghost" / "index.html"])
    assert check(one_page, **FAST) == ["/ghost/: navigation failed (404)"]


def test_classify_navigation():
    assert classify_navigation(200) is None
    assert classify_navigation(301) is None
    assert classify_navigation(404) == "navigation failed (404)"
    assert classify_navigation(500) == "navigation failed (500)"
    assert classify_navigation(None) == "navigation failed (no response)"


def test_main_reports_static_problem(site, capsys):
    inject(site, '<link rel="preconnect" href="https://cdn.example.test">')
    assert main([str(site)]) == 1
    assert "FAIL external request /: cdn.example.test (static)" in capsys.readouterr().out


def test_production_settle_default_is_not_shortened():
    assert inspect.signature(check).parameters["settle_ms"].default == 1500

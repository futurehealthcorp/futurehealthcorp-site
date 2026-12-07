from common import content_pages, redirect_target, url_path, visible_text


def test_visible_text_drops_scripts_styles_and_tags():
    t = visible_text('<style>.a{}</style><p>Hello &amp; <b>bye</b></p><script>secret()</script>')
    assert t == "Hello & bye"


def test_redirect_target_reads_meta_refresh(site):
    assert redirect_target((site / "solutions" / "index.html").read_text()) == "/products/"
    assert redirect_target((site / "index.html").read_text()) is None


def test_content_pages_excludes_redirect_stubs(site):
    paths = [url_path(site, p) for p in content_pages(site)]
    assert paths == ["/", "/products/"]

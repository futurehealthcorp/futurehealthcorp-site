from common import attribute_text, content_pages, redirect_target, url_path, visible_text


def test_visible_text_drops_scripts_styles_and_tags():
    t = visible_text('<style>.a{}</style><p>Hello &amp; <b>bye</b></p><script>secret()</script>')
    assert t == "Hello & bye"


def test_redirect_target_reads_meta_refresh(site):
    assert redirect_target((site / "solutions" / "index.html").read_text()) == "/products/"
    assert redirect_target((site / "index.html").read_text()) is None


def test_content_pages_excludes_redirect_stubs(site):
    paths = [url_path(site, p) for p in content_pages(site)]
    assert paths == ["/", "/products/"]


def test_visible_text_joins_inline_tags_without_space_but_blocks_with_space():
    assert visible_text("<p>clinical-gra<b>de</b></p>") == "clinical-grade"
    assert visible_text("<p>one</p><p>two</p>") == "one two"
    assert visible_text("<article>a</article><abbr>b</abbr>") == "a b"


def test_redirect_target_accepts_quoted_url():
    assert redirect_target("<meta http-equiv=\"refresh\" content=\"0;url='/x/'\">") == "/x/"
    assert redirect_target("<meta http-equiv='refresh' content='0;url=\"/x/\"'>") == "/x/"


def test_attribute_text_collects_attributes_tel_and_ldjson():
    t = attribute_text(
        '<meta name="description" content="C1"><img alt="A1" src="/s.svg">'
        '<a title="T1" aria-label="L1" href="/n/">x</a><a href="tel:+15550100199">y</a>'
        '<script type="application/ld+json">{"k": "J1"}</script>'
        '<script>var alt="NOPE";</script>'
    )
    for want in ("C1", "A1", "T1", "L1", "tel:+15550100199", '"k": "J1"'):
        assert want in t
    assert "NOPE" not in t and "/n/" not in t and "/s.svg" not in t


def test_visible_text_block_breaks_end_sentences_only_when_asked():
    html = "<h2>No extra steps</h2><p>It detects.</p><ul><li>a</li><li>b</li></ul>"
    assert visible_text(html) == "No extra steps It detects. a b"
    t = visible_text(html, block_breaks=True)
    assert t.startswith("No extra steps . It detects. .")
    assert visible_text("<p>clinical-gra<b>de</b></p>", block_breaks=True).startswith("clinical-grade")

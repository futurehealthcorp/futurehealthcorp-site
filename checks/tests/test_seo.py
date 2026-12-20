import json
from pathlib import Path

from check_seo import check, main

FEED = '<link rel="alternate" type="application/rss+xml" title="J" href="/journal/rss.xml">'
ORG = {"@context": "https://schema.org", "@type": "Organization", "name": "X", "url": "https://x/"}
POST_ID = "2026-12-17-note"
TITLE = "A note"
COVER = ('<figure class="noted" data-image-note="illustrative" data-cover><div class="frame">'
         '<img src="/_astro/cover-x.AbC123.webp" alt="A room"></div></figure>')


def ld(*objs):
    return "".join(f'<script type="application/ld+json">{json.dumps(o)}</script>' for o in objs)


def page(body="", head="", journal=True):
    return (f'<!doctype html><html lang="en"><head>{FEED if journal else ""}{head}</head>'
            f"<body><main>{body}</main></body></html>")


def faq_item(q):
    return f'<details class="faq-item" data-products=""><summary>{q}</summary><div class="answer"><p>A</p></div></details>'


def faq_ld(*qs, answer="A"):
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": answer}} for q in qs]}


def post_head(title=TITLE, image=f"/og/journal/{POST_ID}.jpg"):
    og = f'<meta property="og:image" content="https://futurehealthcorp.com{image}">'
    return og + ld({"@type": "BlogPosting", "headline": title})


def rss(*ids):
    items = "".join(f"<item><title>t</title><link>https://futurehealthcorp.com/journal/{i}/</link></item>" for i in ids)
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>J</title>{items}</channel></rss>'


def write(root, rel, text, binary=False):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text) if binary else p.write_text(text, encoding="utf-8")


def make(root, journal=True):
    write(root, "index.html", page(head=ld(ORG), journal=journal))
    write(root, "faq/index.html", page(faq_item("Q1") + faq_item("Q2"), ld(faq_ld("Q1", "Q2")), journal))
    write(root, "old/index.html", '<!doctype html><meta http-equiv="refresh" content="0;url=/">')
    if journal:
        write(root, "journal/index.html", page(
            '<p class="feed"><a href="/journal/rss.xml">Follow new notes with RSS</a></p>'
            f'<ul class="posts"><li><a href="/journal/{POST_ID}/">{TITLE}</a></li></ul>'))
        write(root, f"journal/{POST_ID}/index.html", page(f"<h1>{TITLE}</h1>" + COVER, post_head()))
        write(root, f"og/journal/{POST_ID}.jpg", b"\xff\xd8", binary=True)
        write(root, "journal/rss.xml", rss(POST_ID))
    return Path(root)


def manifest(tmp_path, data):
    p = tmp_path / "manifest.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def test_clean_site_passes(tmp_path):
    root = make(tmp_path / "d")
    assert check(root, manifest(tmp_path, {POST_ID: {"title": TITLE, "cover": "cover-x"}})) == []


def test_site_without_journal_needs_no_feed(tmp_path):
    assert check(make(tmp_path, journal=False)) == []


def test_invalid_json_ld_fails(tmp_path):
    make(tmp_path)
    write(tmp_path, "about/index.html", page(head='<script type="application/ld+json">{"@type": </script>'))
    assert check(tmp_path) == ["/about/: invalid JSON-LD (Expecting value)"]


def test_disclosed_address_fails_even_when_nested(tmp_path):
    make(tmp_path)
    org = dict(ORG, publisher={"@type": "Organization", "address": {"@type": "PostalAddress"}})
    write(tmp_path, "index.html", page(head=ld(org)))
    assert check(tmp_path) == ["/: structured data discloses 'address'"]


def test_disclosed_founder_and_phone_fail(tmp_path):
    make(tmp_path)
    write(tmp_path, "index.html", page(head=ld(dict(ORG, founder={"name": "N"}, telephone="1"))))
    assert check(tmp_path) == ["/: structured data discloses 'founder'", "/: structured data discloses 'telephone'"]


def test_home_without_organization_fails(tmp_path):
    make(tmp_path)
    write(tmp_path, "index.html", page(head=ld({"@type": "WebSite"})))
    assert check(tmp_path) == ["/: no Organization structured data"]


def test_faq_question_missing_from_structured_data_fails(tmp_path):
    make(tmp_path)
    write(tmp_path, "faq/index.html", page(faq_item("Q1") + faq_item("Q2"), ld(faq_ld("Q1"))))
    assert check(tmp_path) == ["/faq/: FAQPage lists 1 questions, page shows 2 (or order/text differs)"]


def test_faq_order_must_match(tmp_path):
    make(tmp_path)
    write(tmp_path, "faq/index.html", page(faq_item("Q1") + faq_item("Q2"), ld(faq_ld("Q2", "Q1"))))
    assert check(tmp_path) == ["/faq/: FAQPage lists 2 questions, page shows 2 (or order/text differs)"]


def test_faq_question_text_with_entities_matches(tmp_path):
    make(tmp_path)
    write(tmp_path, "faq/index.html", page(faq_item("Isn&#39;t it &amp; so?"), ld(faq_ld("Isn't it & so?"))))
    assert check(tmp_path) == []


def test_faq_answer_must_not_be_empty(tmp_path):
    make(tmp_path)
    write(tmp_path, "faq/index.html", page(faq_item("Q1"), ld(faq_ld("Q1", answer=" "))))
    assert check(tmp_path) == ["/faq/: FAQPage question without answer: Q1"]


def test_faq_page_without_faqpage_fails(tmp_path):
    make(tmp_path)
    write(tmp_path, "faq/index.html", page(faq_item("Q1")))
    assert check(tmp_path) == ["/faq/: no FAQPage structured data"]


def test_post_headline_must_match_h1(tmp_path):
    make(tmp_path)
    write(tmp_path, f"journal/{POST_ID}/index.html", page(f"<h1>{TITLE}</h1>", post_head(title="Old title")))
    assert check(tmp_path) == [f"/journal/{POST_ID}/: BlogPosting headline differs from the <h1>"]


def test_post_without_blogposting_fails(tmp_path):
    make(tmp_path)
    og = f'<meta property="og:image" content="/og/journal/{POST_ID}.jpg">'
    write(tmp_path, f"journal/{POST_ID}/index.html", page(f"<h1>{TITLE}</h1>", og))
    assert check(tmp_path) == [f"/journal/{POST_ID}/: no BlogPosting structured data"]


def test_post_share_card_missing_from_build_fails(tmp_path):
    make(tmp_path)
    (tmp_path / "og" / "journal" / f"{POST_ID}.jpg").unlink()
    assert check(tmp_path) == [f"/journal/{POST_ID}/: og:image /og/journal/{POST_ID}.jpg missing from the build"]


def test_stale_share_card_fails_with_manifest(tmp_path):
    root = make(tmp_path / "d")
    assert check(root, manifest(tmp_path, {POST_ID: {"title": "Earlier title", "cover": "cover-x"}})) == [
        f"/journal/{POST_ID}/: share card is stale or missing, run python3 scripts/make_og.py --journal"]


def test_note_missing_from_manifest_fails(tmp_path):
    root = make(tmp_path / "d")
    assert len(check(root, manifest(tmp_path, {}))) == 1


def test_feed_missing_fails(tmp_path):
    make(tmp_path)
    (tmp_path / "journal" / "rss.xml").unlink()
    assert check(tmp_path) == ["/journal/rss.xml: missing although the journal exists"]


def test_feed_missing_a_note_fails(tmp_path):
    make(tmp_path)
    write(tmp_path, "journal/rss.xml", rss())
    assert check(tmp_path) == ["/journal/rss.xml: 0 items, /journal/ lists 1 notes (or links differ)"]


def test_malformed_feed_fails(tmp_path):
    make(tmp_path)
    write(tmp_path, "journal/rss.xml", "<rss><channel><item></channel></rss>")
    problems = check(tmp_path)
    assert len(problems) == 1 and problems[0].startswith("/journal/rss.xml: not well-formed XML")


def test_page_without_feed_link_fails_once_journal_exists(tmp_path):
    make(tmp_path)
    write(tmp_path, "about/index.html", page(journal=False))
    assert check(tmp_path) == ["/about/: no RSS alternate link to /journal/rss.xml"]


def test_main_reports_and_exits(tmp_path, capsys):
    make(tmp_path)
    assert main([str(tmp_path)]) == 0
    assert "OK seo" in capsys.readouterr().out
    write(tmp_path, "index.html", page(head=ld({"@type": "WebSite"})))
    assert main([str(tmp_path)]) == 1
    assert "FAIL /: no Organization" in capsys.readouterr().out


def test_main_usage_errors(tmp_path, capsys):
    assert main([]) == 2
    assert main([str(tmp_path), "--og-manifest"]) == 2


def test_main_empty_dist_fails(tmp_path, capsys):
    assert main([str(tmp_path)]) == 1


def test_journal_index_needs_a_visible_feed_link(tmp_path):
    make(tmp_path)
    p = tmp_path / "journal" / "index.html"
    p.write_text(p.read_text(encoding="utf-8").replace('<a href="/journal/rss.xml">Follow new notes with RSS</a>', ""),
                 encoding="utf-8")
    assert check(tmp_path) == ["/journal/: no visible link to /journal/rss.xml"]


def test_empty_feed_link_text_does_not_count(tmp_path):
    make(tmp_path)
    p = tmp_path / "journal" / "index.html"
    p.write_text(p.read_text(encoding="utf-8").replace("Follow new notes with RSS", ""), encoding="utf-8")
    assert check(tmp_path) == ["/journal/: no visible link to /journal/rss.xml"]


def test_share_card_drawn_from_another_cover_is_stale(tmp_path):
    root = make(tmp_path / "d")
    m = manifest(tmp_path, {POST_ID: {"title": TITLE, "cover": "cover-old"}})
    assert check(root, m) == [f"/journal/{POST_ID}/: share card is stale or missing, run python3 scripts/make_og.py --journal"]


def test_note_without_cover_figure_is_stale(tmp_path):
    root = make(tmp_path / "d")
    p = root / "journal" / POST_ID / "index.html"
    p.write_text(p.read_text(encoding="utf-8").replace(COVER, ""), encoding="utf-8")
    m = manifest(tmp_path, {POST_ID: {"title": TITLE, "cover": "cover-x"}})
    assert check(root, m) == [f"/journal/{POST_ID}/: share card is stale or missing, run python3 scripts/make_og.py --journal"]

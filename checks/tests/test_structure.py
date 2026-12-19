from pathlib import Path

from check_structure import check, main

FULL = ["/products/", "/platform/", "/about/", "/contact/"]


def page(links, body=""):
    nav = "".join(f'<a href="{h}">x</a>' for h in links)
    return ('<!doctype html><html lang="en"><body><header>'
            f'<nav class="nav-desktop" aria-label="Primary" data-astro-cid-x>{nav}</nav></header>'
            f"<main>{body}</main></body></html>")


def faq(products):
    return f'<details class="faq-item" data-products="{products}"><summary>Q</summary></details>'


def posts(*dates):
    items = "".join(f'<li><time datetime="{d}">{d}</time><a href="/journal/p/">P</a></li>' for d in dates)
    return f'<ul class="posts" data-astro-cid-x>{items}</ul>'


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def make(root, *, product_faq="smart-bed carefusion-ai", journal=None):
    nav = FULL + (["/journal/"] if journal is not None else [])
    write(root, "index.html", page(nav))
    write(root, "products/smart-bed/index.html", page(nav, faq(product_faq)))
    write(root, "old/index.html", '<!doctype html><meta http-equiv="refresh" content="0;url=/">')
    if journal is not None:
        write(root, "journal/index.html", page(nav, posts(*journal)))
    return root


def test_clean_build_passes(tmp_path):
    assert check(make(tmp_path)) == []


def test_clean_build_with_journal_passes(tmp_path):
    assert check(make(tmp_path, journal=["2026-12-16", "2026-12-16", "2026-11-01"])) == []


def test_missing_nav_link_fails(tmp_path):
    make(tmp_path)
    write(tmp_path, "about/index.html", page(["/products/", "/about/", "/contact/"]))
    assert check(tmp_path) == ["/about/: primary nav missing /platform/"]


def test_every_primary_nav_is_checked(tmp_path):
    make(tmp_path)
    nav = lambda links: ('<nav aria-label="Primary">' + "".join(f'<a href="{h}">x</a>' for h in links) + "</nav>")
    write(tmp_path, "x/index.html", "<html><body>" + nav(FULL) + nav(["/products/", "/about/", "/contact/"]) + "</body></html>")
    assert check(tmp_path) == ["/x/: primary nav missing /platform/"]


def test_page_without_primary_nav_fails(tmp_path):
    make(tmp_path)
    write(tmp_path, "x/index.html", '<!doctype html><html lang="en"><body><main></main></body></html>')
    assert check(tmp_path) == ["/x/: no primary nav"]


def test_footer_nav_does_not_count(tmp_path):
    make(tmp_path)
    write(tmp_path, "y/index.html", '<html><body><nav aria-label="Footer"><a href="/products/">x</a></nav></body></html>')
    assert check(tmp_path) == ["/y/: no primary nav"]


def test_journal_link_required_once_journal_exists(tmp_path):
    make(tmp_path, journal=["2026-12-16"])
    write(tmp_path, "about/index.html", page(FULL))
    assert check(tmp_path) == ["/about/: primary nav missing /journal/"]


def test_faq_for_another_product_fails(tmp_path):
    make(tmp_path, product_faq="outdoor-monitoring")
    assert check(tmp_path) == ["/products/smart-bed/: FAQ item for outdoor-monitoring"]


def test_faq_without_product_on_product_page_fails(tmp_path):
    make(tmp_path, product_faq="")
    assert check(tmp_path) == ["/products/smart-bed/: FAQ item for (no product)"]


def test_faq_item_without_the_attribute_fails(tmp_path):
    make(tmp_path)
    write(tmp_path, "products/smart-bed/index.html",
          page(FULL, '<details class="faq-item"><summary>Q</summary></details>'))
    assert check(tmp_path) == ["/products/smart-bed/: FAQ item for (no product)"]


def test_mobile_menu_details_is_not_an_faq_item(tmp_path):
    make(tmp_path)
    write(tmp_path, "products/smart-bed/index.html",
          page(FULL, '<details class="nav-mobile"><summary>Menu</summary></details>'))
    assert check(tmp_path) == []


def test_product_id_must_match_a_whole_word(tmp_path):
    make(tmp_path, product_faq="smart-bed-pro")
    assert check(tmp_path) == ["/products/smart-bed/: FAQ item for smart-bed-pro"]


def test_faq_page_may_hold_any_product(tmp_path):
    make(tmp_path)
    write(tmp_path, "faq/index.html", page(FULL, faq("outdoor-monitoring")))
    assert check(tmp_path) == []


def test_journal_out_of_order_fails(tmp_path):
    make(tmp_path, journal=["2026-11-01", "2026-12-16"])
    assert check(tmp_path) == ["/journal/: posts not newest first"]


def test_journal_without_dates_fails(tmp_path):
    make(tmp_path, journal=[])
    assert check(tmp_path) == ["/journal/: no dated posts"]


def test_main_reports_and_exits_1(tmp_path, capsys):
    make(tmp_path, product_faq="x")
    assert main([str(tmp_path)]) == 1
    assert "FAIL /products/smart-bed/: FAQ item for x" in capsys.readouterr().out


def test_main_ok(tmp_path, capsys):
    assert main([str(make(tmp_path))]) == 0
    assert "OK structure" in capsys.readouterr().out


def test_main_usage(capsys):
    assert main([]) == 2


def test_main_no_html(tmp_path, capsys):
    assert main([str(tmp_path)]) == 1
    assert "FAIL no HTML files found" in capsys.readouterr().out


def faq_dir(tmp_path, **files):
    """A temp FAQ source dir: name -> products flow list text, e.g. a="[smart-bed]"."""
    d = tmp_path / "faq-src"
    d.mkdir()
    for name, plist in files.items():
        (d / f"{name}.md").write_text(
            f'---\nquestion: "Q?"\ngroup: products\nproducts: {plist}\norder: 1\n---\n\nAnswer.\n',
            encoding="utf-8")
    return d


def faq_site(tmp_path, product_items, faq_items):
    make(tmp_path, product_faq="smart-bed")
    write(tmp_path, "products/smart-bed/index.html", page(FULL, faq("smart-bed") * product_items))
    write(tmp_path, "faq/index.html", page(FULL, faq("smart-bed") * faq_items))
    return tmp_path


def test_faq_counts_match_passes(tmp_path):
    d = faq_dir(tmp_path, a="[smart-bed]", b="[smart-bed]", c="[]")
    site = tmp_path / "dist"
    site.mkdir()
    faq_site(site, 2, 3)
    assert check(site, faq_dir=d) == []


def test_product_page_missing_faq_items_fails(tmp_path):
    d = faq_dir(tmp_path, a="[smart-bed]", b="[smart-bed]", c="[]")
    site = tmp_path / "dist"
    site.mkdir()
    faq_site(site, 1, 3)
    assert check(site, faq_dir=d) == ["/products/smart-bed/: 1 FAQ items, expected 2"]


def test_product_page_gone_counts_as_zero(tmp_path):
    d = faq_dir(tmp_path, a="[smart-bed, carefusion-ai]")
    site = tmp_path / "dist"
    site.mkdir()
    faq_site(site, 1, 1)
    assert check(site, faq_dir=d) == ["/products/carefusion-ai/: 0 FAQ items, expected 1"]


def test_faq_page_with_wrong_count_fails(tmp_path):
    d = faq_dir(tmp_path, a="[smart-bed]", c="[]")
    site = tmp_path / "dist"
    site.mkdir()
    faq_site(site, 1, 1)
    assert check(site, faq_dir=d) == ["/faq/: 1 FAQ items, expected 2"]


def test_faq_page_missing_fails(tmp_path):
    d = faq_dir(tmp_path, c="[]")
    site = make(tmp_path / "dist")
    assert check(site, faq_dir=d) == [
        "/products/smart-bed/: 1 FAQ items, expected 0",
        "/faq/: 0 FAQ items, expected 1",
    ]


def test_without_faq_dir_counts_are_not_checked(tmp_path):
    assert check(faq_site(tmp_path, 5, 0)) == []


def test_main_faq_dir_option(tmp_path, capsys):
    d = faq_dir(tmp_path, a="[smart-bed]")
    site = tmp_path / "dist"
    site.mkdir()
    faq_site(site, 1, 1)
    assert main([str(site), "--faq-dir", str(d)]) == 0
    faq_site(site, 0, 1)
    assert main([str(site), "--faq-dir", str(d)]) == 1
    assert "FAIL /products/smart-bed/: 0 FAQ items, expected 1" in capsys.readouterr().out


def test_main_faq_dir_without_value_is_usage_error(tmp_path, capsys):
    assert main([str(make(tmp_path)), "--faq-dir"]) == 2


# Rule 5: a written-out count of product lines must match the product pages.

def test_matching_product_line_count_passes(tmp_path):
    make(tmp_path)
    write(tmp_path, "about/index.html", page(FULL, "<p>Our one product line is in development.</p>"))
    assert check(tmp_path) == []


def test_stale_product_line_count_fails(tmp_path):
    make(tmp_path)
    write(tmp_path, "faq/index.html", page(FULL, "<p>All three product lines are in development.</p>"))
    assert check(tmp_path) == ["/faq/: says 'three product lines', site has 1 product pages"]


def test_digit_count_and_case_are_checked(tmp_path):
    make(tmp_path)
    write(tmp_path, "faq/index.html", page(FULL, "<p>Our 2 Product Lines</p>"))
    assert check(tmp_path) == ["/faq/: says '2 Product Lines', site has 1 product pages"]


def test_count_grows_with_product_pages(tmp_path):
    make(tmp_path)
    for pid in ("outdoor-monitoring", "carefusion-ai"):
        write(tmp_path, f"products/{pid}/index.html", page(FULL))
    write(tmp_path, "about/index.html", page(FULL, "<p>Three product lines share one foundation.</p>"))
    assert check(tmp_path) == []


def test_count_in_attribute_or_script_is_ignored(tmp_path):
    make(tmp_path)
    body = '<img alt="x" title="five product lines"><script>const s = "five product lines";</script>'
    write(tmp_path, "about/index.html", page(FULL, body))
    assert check(tmp_path) == []


def test_unnumbered_product_lines_pass(tmp_path):
    make(tmp_path)
    write(tmp_path, "faq/index.html", page(FULL, "<p>Every product line is in development; our product lines share data.</p>"))
    assert check(tmp_path) == []


def note(products=(), newer=None, older=None):
    rel = "".join(f'<a href="/products/{p}/">{p}</a>' for p in products)
    block = f'<section class="related" data-astro-cid-x><h2>Related</h2>{rel}</section>' if products else ""
    nav = ""
    if newer:
        nav += f'<a class="newer" data-astro-cid-x href="{newer}">N</a>'
    if older:
        nav += f'<a class="older" data-astro-cid-x href="{older}">O</a>'
    return block + (f'<nav class="post-nav" aria-label="More notes">{nav}</nav>' if nav else "")


def index_item(slug, date, products=()):
    tags = "".join(f'<a href="/products/{p}/#journal">{p}</a>' for p in products)
    return (f'<li><time datetime="{date}">{date}</time><div><a href="/journal/{slug}/">T</a>'
            f'<p>S</p><p class="tags">{tags}</p></div></li>')


def journal_site(root, *, bed_lists=("/journal/b/",), tags_b=("smart-bed",),
                 b_newer="/journal/a/", b_older=None):
    nav = FULL + ["/journal/"]
    items = index_item("a", "2026-12-18", ["outdoor-monitoring"]) + index_item("b", "2026-12-17", list(tags_b))
    write(root, "index.html", page(nav))
    write(root, "journal/index.html", page(nav, f'<ul class="posts">{items}</ul>'))
    write(root, "journal/a/index.html", page(nav, note(["outdoor-monitoring"], older="/journal/b/")))
    write(root, "journal/b/index.html", page(nav, note(["smart-bed"], newer=b_newer, older=b_older)))
    lst = "".join(f'<li><a href="{h}">T</a></li>' for h in bed_lists)
    block = f'<section class="journal-block" id="journal"><ul>{lst}</ul></section>' if bed_lists else ""
    write(root, "products/smart-bed/index.html", page(nav, block))
    write(root, "products/outdoor-monitoring/index.html",
          page(nav, '<section id="journal"><ul><li><a href="/journal/a/">T</a></li></ul></section>'))
    return root


def test_journal_cross_links_pass(tmp_path):
    assert check(journal_site(tmp_path)) == []


def test_product_page_missing_a_note(tmp_path):
    assert check(journal_site(tmp_path, bed_lists=())) == [
        "/products/smart-bed/: From the journal lists nothing, expected /journal/b/"]


def test_product_page_lists_an_unrelated_note(tmp_path):
    assert check(journal_site(tmp_path, bed_lists=("/journal/a/", "/journal/b/"))) == [
        "/products/smart-bed/: From the journal lists /journal/a/, /journal/b/, expected /journal/b/"]


def test_index_tags_must_match_the_note(tmp_path):
    assert check(journal_site(tmp_path, tags_b=("outdoor-monitoring",))) == [
        "/journal/: tags for /journal/b/ are outdoor-monitoring, expected smart-bed"]


def test_newer_link_must_point_to_the_newer_note(tmp_path):
    assert check(journal_site(tmp_path, b_newer="/journal/b/")) == [
        "/journal/b/: newer link /journal/b/, expected /journal/a/"]


def test_missing_newer_link_is_caught(tmp_path):
    assert check(journal_site(tmp_path, b_newer=None)) == [
        "/journal/b/: newer link missing, expected /journal/a/"]


def test_oldest_note_must_not_link_older(tmp_path):
    assert check(journal_site(tmp_path, b_older="/journal/a/")) == [
        "/journal/b/: older link /journal/a/, expected none"]

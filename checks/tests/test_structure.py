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

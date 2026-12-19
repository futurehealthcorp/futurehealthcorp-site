"""Content rules that only a real build can prove (slow: each test builds a temp copy)."""
import re

import pytest

from test_product_schema import _build, _copy_project

FAQ = "src/content/faq/hiring.md"


@pytest.mark.slow
def test_faq_with_unknown_field_fails_build(tmp_path):
    site = _copy_project(tmp_path)
    p = site / FAQ
    t = p.read_text(encoding="utf-8")
    assert "\norder:" in t
    p.write_text(t.replace("\norder:", "\nprority: 1\norder:", 1), encoding="utf-8")
    r = _build(site)
    assert r.returncode != 0, "an unknown FAQ field must fail the build"
    assert "prority" in r.stdout + r.stderr


@pytest.mark.slow
def test_faq_naming_unknown_product_fails_build(tmp_path):
    site = _copy_project(tmp_path)
    p = site / FAQ
    t = p.read_text(encoding="utf-8")
    assert "\nproducts: []\n" in t
    p.write_text(t.replace("\nproducts: []\n", "\nproducts: [smart-sofa]\n", 1), encoding="utf-8")
    r = _build(site)
    assert r.returncode != 0
    assert 'unknown product "smart-sofa"' in r.stdout + r.stderr


@pytest.mark.slow
def test_journal_post_without_date_fails_build(tmp_path):
    site = _copy_project(tmp_path)
    posts = [p for p in sorted((site / "src/content/journal").glob("*.md"))
             if "\ndraft: true" not in p.read_text(encoding="utf-8")]
    assert posts, "fixture needs a published post"
    post = posts[0]
    t = post.read_text(encoding="utf-8")
    mutated = re.sub(r"(?m)^date:.*\n", "", t, count=1)
    assert mutated != t
    post.write_text(mutated, encoding="utf-8")
    r = _build(site)
    assert r.returncode != 0, "a post without a date must fail the build"
    assert "date" in r.stdout + r.stderr


@pytest.mark.slow
def test_no_published_posts_hides_journal(tmp_path):
    site = _copy_project(tmp_path)
    for md in (site / "src/content/journal").glob("*.md"):
        t = md.read_text(encoding="utf-8")
        if "\ndraft: true" not in t:
            md.write_text(t.replace("---\n", "---\ndraft: true\n", 1), encoding="utf-8")
    r = _build(site)
    assert r.returncode == 0, (r.stdout + r.stderr)[-2000:]
    home = (site / "dist" / "index.html").read_text(encoding="utf-8")
    assert 'href="/journal/"' not in home
    assert not (site / "dist" / "journal").exists()


@pytest.mark.slow
def test_available_product_with_available_now_faq_fails_build(tmp_path):
    site = _copy_project(tmp_path)
    assert (site / "src/content/faq/available-now.md").is_file()
    p = site / "src/content/products/smart-bed.md"
    t = p.read_text(encoding="utf-8")
    assert "\nstage: in-development\n" in t
    p.write_text(t.replace("\nstage: in-development\n", "\nstage: available\n", 1), encoding="utf-8")
    r = _build(site)
    assert r.returncode != 0, "an available product must not ship with the available-now FAQ"
    assert 'FAQ "available-now" says nothing is on sale, but a product is available: update the FAQ' in r.stdout + r.stderr


@pytest.mark.slow
def test_journal_note_naming_unknown_product_fails_build(tmp_path):
    site = _copy_project(tmp_path)
    post = site / "src/content/journal/2026-12-18-one-sentence-not-a-dashboard.md"
    t = post.read_text(encoding="utf-8")
    mutated = re.sub(r"(?m)^products:.*$", "products: [smart-sofa]", t, count=1)
    assert mutated != t, "fixture note needs a products line"
    post.write_text(mutated, encoding="utf-8")
    r = _build(site)
    assert r.returncode != 0, "a note naming an unknown product must fail the build"
    assert 'Journal note "2026-12-18-one-sentence-not-a-dashboard" names unknown product "smart-sofa"' in r.stdout + r.stderr


@pytest.mark.slow
def test_published_note_without_cover_fails_build(tmp_path):
    site = _copy_project(tmp_path)
    post = site / "src/content/journal/2026-12-18-one-sentence-not-a-dashboard.md"
    t = post.read_text(encoding="utf-8")
    mutated = re.sub(r"(?m)^cover:.*\n", "", t, count=1)
    assert mutated != t, "fixture note needs a cover line"
    post.write_text(mutated, encoding="utf-8")
    r = _build(site)
    assert r.returncode != 0, "a published note without a cover must fail the build"
    assert "published note needs cover and coverAlt" in r.stdout + r.stderr

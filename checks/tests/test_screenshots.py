from screenshots import shoot


def test_missing_page_is_recorded_as_error(site, tmp_path):
    # a page that is listed but cannot be served
    import screenshots
    orig = screenshots.content_pages
    screenshots.content_pages = lambda r: orig(r) + [site / "ghost" / "index.html"]
    try:
        shots, errors = shoot(site, tmp_path / "out")
    finally:
        screenshots.content_pages = orig
    assert any(e.endswith("/ghost/: HTTP 404") for e in errors)


def test_clean_site_has_no_errors(site, tmp_path):
    shots, errors = shoot(site, tmp_path / "out")
    assert errors == [] and len(shots) == 6

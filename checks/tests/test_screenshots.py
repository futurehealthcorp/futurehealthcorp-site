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


def test_hidden_lazy_image_does_not_hang(site, tmp_path):
    # A lazy image that is display:none never loads; waiting for it must not block forever.
    import signal
    from conftest import inject

    def _timeout(*_):
        raise TimeoutError("screenshots hung on a hidden lazy image")

    from PIL import Image as PILImage
    PILImage.new("RGB", (8, 8), "white").save(site / "lazy.png")
    inject(site, '<div style="height:4000px"></div><img src="/lazy.png" alt="" loading="lazy" style="display:none">')
    old = signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(60)
    try:
        shots, errors = shoot(site, tmp_path / "out")
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)
    assert errors == [] and len(shots) == 6

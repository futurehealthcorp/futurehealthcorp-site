from check_budget import check, main, page_problems, page_weights
from conftest import inject


def _mk(site, rel, n):
    f = site / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"x" * n)


def test_small_site_passes(site):
    assert check(site, file_limit=5_000) == []
    assert page_problems(site, page_limit=10_000) == []


def test_single_file_over_budget_fails(site):
    _mk(site, "big.bin", 6_000)
    assert check(site, file_limit=5_000) == ["file /big.bin: 6000 bytes > 5000"]


def test_page_over_budget_fails(site):
    (site / "big.js").write_text("//" + "x" * 20_000, encoding="utf-8")
    inject(site, '<script src="/big.js"></script>')
    problems = page_problems(site, page_limit=10_000)
    assert len(problems) == 1 and problems[0].startswith("page /: ")


def test_lazy_image_far_down_the_page_counts(site):
    _mk(site, "pic.png", 20_000)
    inject(site, '<div style="height:4000px"></div><img src="/pic.png" alt="" loading="lazy">')
    problems = page_problems(site, page_limit=10_000)
    assert len(problems) == 1 and problems[0].startswith("page /: ")


def test_files_not_used_by_a_page_do_not_count(site):
    _mk(site, "unused.bin", 50_000)
    assert page_problems(site, page_limit=10_000) == []


def test_video_under_media_does_not_count_as_page_weight(site):
    _mk(site, "media/hero.mp4", 30_000)
    inject(site, '<video src="/media/hero.mp4" preload="auto" muted></video>')
    assert page_weights(site)["/"] < 10_000


def test_main_without_argument_prints_usage(capsys):
    assert main([]) == 2
    assert "usage" in capsys.readouterr().err


def test_main_fails_on_missing_dist(tmp_path, capsys):
    assert main([str(tmp_path / "nope")]) == 1
    assert "FAIL no files found in" in capsys.readouterr().out


def test_main_fails_on_empty_dist(tmp_path, capsys):
    assert main([str(tmp_path)]) == 1
    assert "FAIL no files found in" in capsys.readouterr().out


def test_main_passes_on_small_site(site, capsys):
    assert main([str(site)]) == 0
    assert capsys.readouterr().out.startswith("OK budget")


def test_production_limits_are_not_loosened():
    import inspect
    import check_budget
    assert check_budget.PAGE_LIMIT == 1_000_000
    assert inspect.signature(page_problems).parameters["page_limit"].default == 1_000_000
    p = inspect.signature(check).parameters
    assert p["file_limit"].default == 400_000
    assert p["media_total_limit"].default == 3_000_000 and p["media_file_limit"].default == 2_000_000


def test_video_under_media_has_its_own_file_budget(site):
    _mk(site, "media/hero.mp4", 30_000)
    assert check(site, file_limit=5_000, media_total_limit=50_000, media_file_limit=40_000) == []


def test_video_outside_media_gets_the_normal_file_limit(site):
    _mk(site, "assets/hero.mp4", 30_000)
    assert check(site, file_limit=5_000, media_total_limit=50_000, media_file_limit=40_000) == [
        "file /assets/hero.mp4: 30000 bytes > 5000"]


def test_non_video_under_media_gets_the_normal_file_limit(site):
    _mk(site, "media/poster.jpg", 30_000)
    assert check(site, file_limit=5_000, media_total_limit=50_000, media_file_limit=40_000) == [
        "file /media/poster.jpg: 30000 bytes > 5000"]


def test_single_video_over_media_file_limit_fails(site):
    _mk(site, "media/hero.mp4", 45_000)
    assert check(site, file_limit=5_000, media_total_limit=100_000, media_file_limit=40_000) == [
        "file /media/hero.mp4: 45000 bytes > 40000"]


def test_videos_over_media_total_fail(site):
    _mk(site, "media/a.mp4", 30_000)
    _mk(site, "media/b.mp4", 30_000)
    assert check(site, file_limit=5_000, media_total_limit=50_000, media_file_limit=40_000) == [
        "media total 60000 bytes > 50000"]


def test_share_cards_have_their_own_file_limit(site):
    _mk(site, "og/journal/note-1.png", 60_000)
    _mk(site, "og/journal/note-2.jpg", 60_000)
    assert check(site, file_limit=5_000) == []


def test_oversized_share_card_fails(site):
    _mk(site, "og/journal/note.png", 150_001)
    assert check(site, file_limit=5_000) == ["file /og/journal/note.png: 150001 bytes > 150000"]


def test_jpeg_share_cards_have_their_own_budget(site):
    _mk(site, "og/journal/note.jpg", 150_001)
    assert check(site, file_limit=5_000) == ["file /og/journal/note.jpg: 150001 bytes > 150000"]


def test_png_elsewhere_under_og_gets_the_normal_file_limit(site):
    _mk(site, "og/other.png", 30_000)
    assert check(site, file_limit=5_000) == ["file /og/other.png: 30000 bytes > 5000"]


def test_share_card_limit_is_not_loosened():
    import check_budget
    assert check_budget.SHARE_CARD_LIMIT == 150_000


def test_hidden_lazy_image_does_not_hang(site):
    import signal

    def _timeout(*_):
        raise TimeoutError("page weight hung on a hidden lazy image")

    from PIL import Image as PILImage
    PILImage.new("RGB", (8, 8), "white").save(site / "lazy.png")
    inject(site, '<div style="height:4000px"></div><img src="/lazy.png" alt="" loading="lazy" style="display:none">')
    old = signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(60)
    try:
        assert page_problems(site, page_limit=10_000) == []
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)

from check_budget import check, main


def test_small_site_passes(site):
    assert check(site, total_limit=10_000, file_limit=5_000) == []


def test_total_over_budget_fails(site):
    (site / "big.bin").write_bytes(b"x" * 20_000)
    problems = check(site, total_limit=10_000, file_limit=50_000)
    assert len(problems) == 1 and problems[0].startswith("total ")


def test_single_file_over_budget_fails(site):
    (site / "big.bin").write_bytes(b"x" * 6_000)
    assert check(site, total_limit=100_000, file_limit=5_000) == ["file /big.bin: 6000 bytes > 5000"]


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
    p = inspect.signature(check).parameters
    assert p["total_limit"].default == 2_000_000 and p["file_limit"].default == 400_000
    assert p["media_total_limit"].default == 3_000_000 and p["media_file_limit"].default == 2_000_000


def _mk(site, rel, n):
    f = site / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b"x" * n)


def test_video_under_media_has_its_own_budget(site):
    _mk(site, "media/hero.mp4", 30_000)
    assert check(site, total_limit=10_000, file_limit=5_000,
                 media_total_limit=50_000, media_file_limit=40_000) == []


def test_video_outside_media_counts_as_page_weight(site):
    _mk(site, "assets/hero.mp4", 30_000)
    problems = check(site, total_limit=10_000, file_limit=5_000,
                     media_total_limit=50_000, media_file_limit=40_000)
    assert "file /assets/hero.mp4: 30000 bytes > 5000" in problems
    assert any(x.startswith("total ") for x in problems)


def test_non_video_under_media_counts_as_page_weight(site):
    _mk(site, "media/poster.jpg", 30_000)
    problems = check(site, total_limit=10_000, file_limit=5_000,
                     media_total_limit=50_000, media_file_limit=40_000)
    assert "file /media/poster.jpg: 30000 bytes > 5000" in problems


def test_single_video_over_media_file_limit_fails(site):
    _mk(site, "media/hero.mp4", 45_000)
    assert check(site, total_limit=10_000, file_limit=5_000,
                 media_total_limit=100_000, media_file_limit=40_000) == [
        "file /media/hero.mp4: 45000 bytes > 40000"]


def test_videos_over_media_total_fail(site):
    _mk(site, "media/a.mp4", 30_000)
    _mk(site, "media/b.mp4", 30_000)
    assert check(site, total_limit=10_000, file_limit=5_000,
                 media_total_limit=50_000, media_file_limit=40_000) == [
        "media total 60000 bytes > 50000"]


def test_share_cards_do_not_count_as_page_weight(site):
    for i in range(3):
        _mk(site, f"og/journal/note-{i}.png", 60_000)
    assert check(site, total_limit=10_000, file_limit=5_000) == []


def test_oversized_share_card_fails(site):
    _mk(site, "og/journal/note.png", 150_001)
    assert check(site, total_limit=10_000, file_limit=5_000) == ["file /og/journal/note.png: 150001 bytes > 150000"]


def test_png_elsewhere_under_og_counts_as_page_weight(site):
    _mk(site, "og/other.png", 30_000)
    problems = check(site, total_limit=10_000, file_limit=5_000)
    assert "file /og/other.png: 30000 bytes > 5000" in problems
    assert any(x.startswith("total ") for x in problems)


def test_share_card_limit_is_not_loosened():
    import check_budget
    assert check_budget.SHARE_CARD_LIMIT == 150_000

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

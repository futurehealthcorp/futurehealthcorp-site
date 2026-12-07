from check_requests import check, main
from conftest import inject


def test_clean_site_makes_no_external_requests(site):
    assert check(site) == []


def test_google_fonts_stylesheet_is_caught(site):
    inject(site, '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter">')
    assert check(site) == ["/: fonts.googleapis.com"]


def test_external_script_on_a_subpage_is_caught(site):
    inject(site, '<script src="https://www.googletagmanager.com/gtag/js"></script>', page="products/index.html")
    assert check(site) == ["/products/: www.googletagmanager.com"]


def test_allowed_host_is_not_reported(site):
    inject(site, '<img src="https://api.web3forms.com/pixel.gif" alt="">')
    assert check(site) == []


def test_main_fails_on_missing_dist(tmp_path, capsys):
    assert main([str(tmp_path / "nope")]) == 1
    assert "FAIL no HTML files found in" in capsys.readouterr().out


def test_main_fails_on_empty_dist(tmp_path, capsys):
    assert main([str(tmp_path)]) == 1
    assert "FAIL no HTML files found in" in capsys.readouterr().out


def test_main_without_argument_prints_usage(capsys):
    assert main([]) == 2
    assert "usage" in capsys.readouterr().err


def test_main_reports_failure_for_external_request(site, capsys):
    inject(site, '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter">')
    assert main([str(site)]) == 1
    assert "FAIL external request /: fonts.googleapis.com" in capsys.readouterr().out

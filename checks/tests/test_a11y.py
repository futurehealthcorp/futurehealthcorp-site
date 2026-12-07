from check_a11y import main, motion_problems, static_problems
from conftest import inject


def test_clean_site_has_no_static_problems(site):
    assert static_problems(site) == []


def test_img_without_alt_is_caught(site):
    inject(site, '<img src="/a.svg">')
    assert static_problems(site) == ["/: <img> without alt"]


def test_svg_with_role_img_needs_a_label(site):
    inject(site, '<svg role="img" viewBox="0 0 1 1"></svg>')
    assert static_problems(site) == ["/: <svg role=img> without aria-label"]


def test_page_without_lang_is_caught(site):
    p = site / "products" / "index.html"
    p.write_text(p.read_text().replace('<html lang="en">', "<html>"))
    assert static_problems(site) == ["/products/: <html> without lang"]


def test_running_animation_under_reduced_motion_is_caught(site):
    inject(site, '<style>@keyframes s{to{opacity:.5}}</style><div class="heartline--hero"><span style="animation:s 2s infinite">x</span></div>')
    problems = motion_problems(site)
    assert problems and all(p.startswith("/: ") for p in problems)


def test_animation_disabled_under_reduced_motion_passes(site):
    inject(site, '<style>@keyframes s{to{opacity:.5}} @media (prefers-reduced-motion: reduce){*{animation:none!important}}</style>'
                 '<span style="animation:s 2s infinite">x</span>')
    assert motion_problems(site) == []


def test_main_without_argument_prints_usage(capsys):
    assert main([]) == 2
    assert "usage" in capsys.readouterr().err


def test_main_fails_on_missing_dist(tmp_path, capsys):
    assert main([str(tmp_path / "nope")]) == 1
    assert "FAIL no HTML files found in" in capsys.readouterr().out


def test_main_fails_on_empty_dist(tmp_path, capsys):
    assert main([str(tmp_path)]) == 1
    assert "FAIL no HTML files found in" in capsys.readouterr().out


def test_main_reports_failure(site, capsys):
    inject(site, '<img src="/a.svg">')
    assert main([str(site)]) == 1
    assert "FAIL /: <img> without alt" in capsys.readouterr().out

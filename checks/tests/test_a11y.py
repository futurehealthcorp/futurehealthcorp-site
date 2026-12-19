import shutil
from pathlib import Path

from check_a11y import main, motion_problems, size_problems, static_problems
from conftest import inject

HERO_VIDEO = Path(__file__).resolve().parents[2] / "public" / "media" / "hero-1214.mp4"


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


def test_animation_on_pseudo_element_is_caught(site):
    inject(site, '<style>@keyframes s{to{opacity:.5}} .p::after{content:"";animation:s 2s infinite}</style><div class="p">x</div>')
    problems = motion_problems(site)
    assert problems and any("::after" in p for p in problems)


_TRANSITION = ('<style>.t{opacity:1;transition:opacity 2s linear} .t.on{opacity:.2}'
               '%s</style><div class="t">x</div>'
               '<script>requestAnimationFrame(()=>requestAnimationFrame(()=>document.querySelector(".t").classList.add("on")))</script>')


def test_running_transition_under_reduced_motion_is_caught(site):
    inject(site, _TRANSITION % "")
    assert motion_problems(site)


def test_transition_disabled_under_reduced_motion_passes(site):
    inject(site, _TRANSITION % "@media (prefers-reduced-motion: reduce){*{transition:none!important}}")
    assert motion_problems(site) == []


def test_img_without_alt_inside_script_string_is_ignored(site):
    inject(site, '<script>var s = \'<img src="/a.svg">\';</script>')
    assert static_problems(site) == []


def test_data_alt_does_not_count_as_alt(site):
    inject(site, '<img data-alt="x" src="/a.svg">')
    assert static_problems(site) == ["/: <img> without alt"]


def test_empty_alt_is_valid(site):
    inject(site, '<img alt="" src="/a.svg">')
    assert static_problems(site) == []


def test_svg_with_empty_aria_label_is_caught(site):
    inject(site, '<svg role="img" aria-label="" viewBox="0 0 1 1"></svg>')
    assert static_problems(site) == ["/: <svg role=img> without aria-label"]


def test_bare_alt_attribute_is_valid(site):
    # minified HTML writes alt="" as a bare `alt`
    inject(site, '<img alt src="/a.svg">')
    assert static_problems(site) == []


def test_video_with_autoplay_is_caught(site):
    inject(site, '<video autoplay muted loop playsinline src="/v.mp4"></video>')
    problems = static_problems(site)
    assert problems == ["/: <video autoplay> ignores reduced motion"]
    assert "reduced motion" in problems[0]


def test_video_without_autoplay_passes(site):
    inject(site, '<video muted loop playsinline src="/v.mp4"></video>')
    assert static_problems(site) == []


def test_autoplay_lookalikes_are_not_autoplay(site):
    inject(site, '<video data-autoplay muted src="/autoplay.mp4" class="x-autoplay"></video>')
    assert static_problems(site) == []


def test_bare_autoplay_at_end_of_tag_is_caught(site):
    inject(site, '<video muted\nautoplay>')
    assert static_problems(site) == ["/: <video autoplay> ignores reduced motion"]


def _with_video(site, fragment):
    shutil.copy(HERO_VIDEO, site / "v.mp4")
    inject(site, fragment)


def test_video_playing_under_reduced_motion_is_caught(site):
    _with_video(site, '<video muted loop playsinline autoplay src="/v.mp4"></video>')
    assert "/: video playing under reduced motion" in motion_problems(site)


def test_video_started_only_without_reduced_motion_passes(site):
    _with_video(site, '<video muted loop playsinline src="/v.mp4"></video>'
                      "<script>const v = document.querySelector('video');"
                      "if (matchMedia('(prefers-reduced-motion: no-preference)').matches) v.play();</script>")
    assert motion_problems(site) == []


def test_any_element_with_role_img_needs_a_label(site):
    inject(site, '<div class="flow" role="img"><span>Sensor</span></div>')
    assert static_problems(site) == ["/: <div role=img> without aria-label"]


def test_figure_with_role_img_and_label_passes(site):
    inject(site, '<figure role="img" aria-label="Four layers"><div>x</div></figure>')
    assert static_problems(site) == []


def test_small_tap_target_is_caught(site):
    inject(site, '<nav><a href="/x/" style="display:block;width:60px;height:20px;overflow:hidden">Careers</a></nav>')
    assert size_problems(site) == ['/: tap target a "Careers" is 60x20px (min 24x24)']


def test_inline_link_in_text_is_exempt(site):
    inject(site, '<p>Read <a href="/x/" style="font-size:12px">more</a> here.</p>')
    assert size_problems(site) == []


def test_hidden_honeypot_is_exempt(site):
    inject(site, '<input type="checkbox" tabindex="-1" aria-hidden="true">')
    assert size_problems(site) == []


def test_tiny_text_is_caught(site):
    inject(site, '<span style="font-size:11px">Design render</span>')
    assert size_problems(site) == ['/: text "Design render" is 11px (min 12px)']


def test_twelve_pixel_text_passes(site):
    inject(site, '<span style="font-size:12px">Design render</span>')
    assert size_problems(site) == []


def test_labelled_photo_passes(site):
    inject(site, '<figure data-image-note="illustrative"><img src="/_astro/room.abc.webp" alt="A quiet room"></figure>')
    assert static_problems(site) == []


def test_photo_without_label_is_caught(site):
    inject(site, '<div><img src="/_astro/room.abc.webp" alt="A quiet room"></div>')
    assert static_problems(site) == ["/: image room.abc.webp has no image-note label"]


def test_unknown_label_value_is_caught(site):
    inject(site, '<figure data-image-note="photo"><img src="/_astro/room.abc.webp" alt="A quiet room"></figure>')
    assert static_problems(site) == ["/: image room.abc.webp has no image-note label"]


def test_decorative_photo_is_exempt(site):
    inject(site, '<img src="/_astro/room.abc.webp" alt="">')
    assert static_problems(site) == []


def test_markdown_image_with_italic_caption_passes(site):
    inject(site, '<p><img src="/_astro/drawing.abc.webp" alt="Line drawing"></p>\n<p><em>Design drawing.</em></p>')
    assert static_problems(site) == []


def test_markdown_image_without_caption_is_caught(site):
    inject(site, '<p><img src="/_astro/drawing.abc.webp" alt="Line drawing"></p><p>Next paragraph.</p>')
    assert static_problems(site) == ["/: image drawing.abc.webp has no image-note label"]

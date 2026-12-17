import pytest

from pathlib import Path

from check_wording import RULES, main, scan
from conftest import inject


def test_clean_site_passes(site):
    assert scan(site) == []


def test_banned_words_only_inside_script_pass(tmp_path):
    (tmp_path / "index.html").write_text(
        "<!doctype html><title>T</title><body><p>Hello</p>"
        "<script>var s = 'clinical-grade FDA approved';</script></body>",
        encoding="utf-8",
    )
    assert scan(tmp_path) == []


CL, FDA, RANK, STAR, ADDR, PHONE, COMP = (
    "clinical-grade claim", "FDA claim", "ranking claim", "star rating",
    "old address", "phone number", "compliance claim",
)
HYPE, DIAG = "hype claim", "diagnostic claim"

POSITIVE = [
    ("<p>Our clinical-grade sensors</p>", CL),
    ("<p>Clinical grade accuracy</p>", CL),
    ("<p>medical-grade device</p>", CL),
    ("<p>hospital grade</p>", CL),
    ("<p>clinically proven results</p>", CL),
    ("<p>clinically validated</p>", CL),
    ("<p>clinically tested</p>", CL),
    ("<p>clinical\u2011grade</p>", CL),
    ("<p>clinical&shy;grade</p>", CL),
    ("<p>clinical-gra<b>de</b></p>", CL),
    ("<p>FDA approved device</p>", FDA),
    ("<p>FDA-cleared</p>", FDA),
    ("<p>FDA-certified</p>", FDA),
    ("<p>FDA registered facility</p>", FDA),
    ("<p>FDA authorized</p>", FDA),
    ("<p>cleared by the FDA</p>", FDA),
    ("<p>approved by FDA</p>", FDA),
    ("<p>FDA 510(k) pending</p>", FDA),
    ("<p>HIPAA compliant</p>", COMP),
    ("<p>HIPAA-certified</p>", COMP),
    ("<p>CE marked</p>", COMP),
    ("<p>CE-certified</p>", COMP),
    ("<p>ISO 13485 certified</p>", COMP),
    ("<p>The #1 platform</p>", RANK),
    ("<p>No. 1 in care</p>", RANK),
    ("<p>number one choice</p>", RANK),
    ("<p>Number 1 choice</p>", RANK),
    ("<p>&#9733;&#9733;&#9733;&#9733;&#9733;</p>", STAR),
    ("<p>\u2606</p>", STAR),
    ("<p>\u2b50</p>", STAR),
    ("<p>\U0001f31f</p>", STAR),
    ("<p>\u2730</p>", STAR),
    ("<p>\u272a</p>", STAR),
    ("<p>\u2b51</p>", STAR),
    ("<p>5-star rated</p>", STAR),
    ("<p>4.8 stars</p>", STAR),
    ("<p>rated 5/5</p>", STAR),
    ("<p>4.8/5 stars</p>", STAR),
    ("<p>3 / 5 rating</p>", STAR),
    ('<a href="tel:5550100199">x</a>', PHONE),
    ('<a href="tel:+44-20-7946-0958">x</a>', PHONE),
    ("<p>7200 Tech Hub Circle</p>", ADDR),
    ("<p>Call +1 (555) 010-0199</p>", PHONE),
    ("<p>Call 555-010-0199</p>", PHONE),
    ("<p>Call +15550100199</p>", PHONE),
    ("<p>Call +44 20 7946 0958</p>", PHONE),
    ('<meta name="description" content="clinical-grade sensors">', CL),
    ('<img src="/a.svg" alt="FDA approved">', FDA),
    ('<a href="/x/" title="No. 1 choice">x</a>', RANK),
    ('<a href="tel:+15550100199">Call us</a>', PHONE),
    ('<script type="application/ld+json">{"telephone": "+1 555 010 0199"}</script>', PHONE),
    ("<p>world-class sensing</p>", HYPE),
    ("<p>World class team</p>", HYPE),
    ("<p>best-in-class</p>", HYPE),
    ("<p>cutting-edge AI</p>", HYPE),
    ("<p>state-of-the-art models</p>", HYPE),
    ("<p>a revolutionary device</p>", HYPE),
    ("<p>revolutionizing care</p>", HYPE),
    ("<p>revolutionising care</p>", HYPE),
    ("<p>a breakthrough in sleep</p>", HYPE),
    ("<p>game-changing</p>", HYPE),
    ("<p>guaranteed results</p>", HYPE),
    ("<p>We guarantee accuracy</p>", HYPE),
    ("<p>It guarantees accuracy</p>", HYPE),
    ("<p>Guaranteed to work</p>", HYPE),
    ("<p>enterprise-grade</p>", HYPE),
    ("<p>industry-leading</p>", HYPE),
    ("<p>unparalleled accuracy</p>", HYPE),
    ("<p>It detects heart disease early</p>", DIAG),
    ("<p>predicts chronic conditions</p>", DIAG),
    ("<p>diagnoses sleep apnoea conditions</p>", DIAG),
    ("<p>detects infections</p>", DIAG),
    ("<p>Designed to diagnose disease early</p>", DIAG),
    ("<p>can detect heart disease</p>", DIAG),
    ("<p>detects early-stage diseases</p>", DIAG),
    ("<p>detects a urinary tract infection</p>", DIAG),
    ("<p>It identifies diseases</p>", DIAG),
    ("<h2>No extra steps</h2><p>It detects heart disease early.</p>", DIAG),
    ("<ul><li>Nothing to wear</li><li>Detects heart disease early</li></ul>", DIAG),
]


@pytest.mark.parametrize("fragment,rule", POSITIVE)
def test_each_rule_catches_its_pattern(site, fragment, rule):
    inject(site, fragment)
    assert [r for _, r in scan(site)] == [rule]


def test_every_rule_has_a_positive_case():
    assert {name for name, _ in RULES} == {rule for _, rule in POSITIVE}


@pytest.mark.parametrize("fragment", [
    "Issue #12", "#10302F", "Founded 2024", "May 8, 2024", "2024-05-08",
    "version 1.2.3", "#1,000 units", "Section 1", "In development",
    "Designed for clinical settings", "ISO 8601 dates",
    "Released 1/5/2026", "Step 3/5 done", "Tel: call us",
    "Not designed to diagnose or treat any condition",
    "It suggests a diagnosis code", "Leading to fewer rounds", "A leading cause of falls",
    "State of the ward at night", "Detects movement and pressure changes",
    "We cannot guarantee that data sent over the internet is secure.",
    "a 30-day money-back guarantee",
    "It never diagnoses or predicts any condition.",
    "Staff are alerted when it detects changes in condition.",
    "None of our products is designed to diagnose or treat a condition on its own.",
    "Insights are intended for general wellness, such as effort, sleep and recovery, and are not designed to diagnose or treat any condition.",
    "Nothing we build is meant to replace professional judgement or to diagnose or treat a condition on its own.",
    "Insights are intended for general wellness, not for diagnosing or treating any condition.",
    "When the software suggests a diagnosis or procedure code",
])
def test_innocent_text_does_not_fire(site, fragment):
    inject(site, f"<p>{fragment}</p>")
    assert scan(site) == []


def test_redirect_stubs_are_scanned_too(site):
    inject(site, "<p>clinical-grade</p>", page="solutions/index.html")
    assert scan(site) == [("/solutions/", "clinical-grade claim")]


def test_report_never_prints_the_matched_text(site, capsys):
    inject(site, "<p>Call +1 (555) 010-0199</p>")
    assert main([str(site)]) == 1
    out = capsys.readouterr().out
    assert "010-0199" not in out and "phone number" in out


def test_main_ok_on_clean_site(site, capsys):
    assert main([str(site)]) == 0
    assert "OK wording" in capsys.readouterr().out


def test_main_without_argument_is_usage_error(capsys):
    assert main([]) == 2
    c = capsys.readouterr()
    assert "usage" in (c.out + c.err).lower()


def test_main_fails_on_missing_path(tmp_path, capsys):
    missing = tmp_path / "nope"
    assert main([str(missing)]) == 1
    assert f"FAIL no HTML files found in {missing}" in capsys.readouterr().out


def test_main_fails_on_dir_without_html(tmp_path, capsys):
    assert main([str(tmp_path)]) == 1
    assert "FAIL no HTML files found" in capsys.readouterr().out


def test_hype_in_a_redirect_stub_url_is_ignored(site):
    inject(site, "<code>/revolutionizing-health/</code>", page="solutions/index.html")
    assert scan(site) == []


def test_hype_on_a_content_page_is_caught(site):
    inject(site, "<code>/revolutionizing-health/</code>")
    assert scan(site) == [("/", "hype claim")]

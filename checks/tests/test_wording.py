import pytest

from check_wording import RULES, scan
from conftest import inject


def test_clean_site_passes(site):
    assert scan(site) == []


def test_banned_words_inside_scripts_are_ignored(site):
    # CLEAN_PAGE already has "clinical-grade" inside a <script>; only visible text counts.
    assert scan(site) == []


@pytest.mark.parametrize("fragment,rule", [
    ("<p>Our clinical-grade sensors</p>", "clinical-grade claim"),
    ("<p>Clinical grade accuracy</p>", "clinical-grade claim"),
    ("<p>FDA approved device</p>", "FDA claim"),
    ("<p>FDA-cleared</p>", "FDA claim"),
    ("<p>The #1 platform</p>", "ranking claim"),
    ("<p>&#9733;&#9733;&#9733;&#9733;&#9733;</p>", "star rating"),
    ("<p>7200 Tech Hub Circle</p>", "old address"),
    ("<p>Call +1 (555) 010-0199</p>", "phone number"),
    ("<p>Call 555-010-0199</p>", "phone number"),
])
def test_each_rule_catches_its_pattern(site, fragment, rule):
    inject(site, fragment)
    found = scan(site)
    assert [r for _, r in found] == [rule]


def test_redirect_stubs_are_scanned_too(site):
    inject(site, "<p>clinical-grade</p>", page="solutions/index.html")
    assert scan(site) == [("/solutions/", "clinical-grade claim")]


def test_report_never_prints_the_matched_text(site, capsys):
    from check_wording import main
    inject(site, "<p>Call +1 (555) 010-0199</p>")
    assert main([str(site)]) == 1
    out = capsys.readouterr().out
    assert "010-0199" not in out and "phone number" in out


def test_every_rule_has_a_test():
    tested = {"clinical-grade claim", "FDA claim", "ranking claim", "star rating", "old address", "phone number"}
    assert {name for name, _ in RULES} == tested

"""check_unlinked.py, tested with made-up terms only.

The real terms live in a private file outside the repo, so nothing in this repo
(including these tests) names them.
"""
import subprocess
from pathlib import Path

import pytest

import check_unlinked
from check_unlinked import load_rules, main, scan_dist, scan_history, scan_repo

KEY = "0000aaaa-1111-2222-3333-444455556666"
ZORBO = r"\bzorbo(?!nic)"
TERMS = "# made-up terms for tests\n\nacme corp\n   \nre:" + ZORBO + "\n" + KEY + "\n"


@pytest.fixture
def terms_file(tmp_path_factory):
    # Kept out of tmp_path: the `site` fixture is tmp_path itself and is scanned whole.
    p = tmp_path_factory.mktemp("terms") / "terms.txt"
    p.write_text(TERMS, encoding="utf-8")
    return p


@pytest.fixture
def rules(terms_file):
    return load_rules(terms_file)


@pytest.fixture
def use_terms(monkeypatch, terms_file):
    monkeypatch.setenv("FH_UNLINKED_TERMS", str(terms_file))
    return terms_file


def _write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        p.write_bytes(text)
    else:
        p.write_text(text, encoding="utf-8")
    return p


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=T", "-c", "user.email=t@example.invalid",
                    "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)


def _repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    return repo


# --- terms file ---------------------------------------------------------------

def test_load_rules_skips_comments_and_blank_lines(rules):
    assert [label for label, _ in rules] == ["acme corp", ZORBO, KEY]


def test_missing_or_comment_only_terms_file_gives_no_rules(tmp_path):
    assert load_rules(tmp_path / "nope.txt") == []
    only_comments = _write(tmp_path, "c.txt", "# nothing\n\n")
    assert load_rules(only_comments) == []


def test_bad_regex_in_terms_file_is_an_error(tmp_path):
    with pytest.raises(ValueError):
        load_rules(_write(tmp_path, "bad.txt", "re:(unclosed\n"))


def test_default_terms_file_is_outside_the_repo():
    root = Path(check_unlinked.__file__).resolve().parents[1]
    assert not check_unlinked.DEFAULT_TERMS.resolve().is_relative_to(root)
    assert check_unlinked.DEFAULT_TERMS.parent == root.parent / "private"


# --- build scan ---------------------------------------------------------------

def test_clean_site_passes(site, rules):
    assert scan_dist(site, rules) == []


@pytest.mark.parametrize("text", [
    "Acme Corp", "ACME-CORP", "acme_corp", "acme.corp", "acme  \n corp", "acmecorp",
    "AcmeCorporation", "acme\u00adcorp", "acme\u200bcorp", "acme\u200ccorp",
    "acme\u2060corp", "acme\u2011corp", "acme\u2014corp",
    "acme\u200dcorp", "acme\ufeffcorp", "acme\u2212corp",
    "acme\u00b7corp", "acme\ufe63corp", "acme\uff0dcorp",
])
def test_phrase_variants_are_caught(site, rules, text):
    _write(site, "_astro/a.js", f"const s = '{text}';")
    assert scan_dist(site, rules) == [("/_astro/a.js", "acme corp")]


@pytest.mark.parametrize("text", ["lacme corp", "acme", "corp acme", "zorbonic", "azorbo", "acme cor"])
def test_lookalikes_pass(site, rules, text):
    _write(site, "a.txt", text)
    assert scan_dist(site, rules) == []


def test_regex_rule_reports_its_pattern(site, rules):
    _write(site, "about/index.html", "<p>Zorbo live</p>")
    assert scan_dist(site, rules) == [("/about/index.html", ZORBO)]


@pytest.mark.parametrize("fragment", [
    "Acme&nbsp;Corp", "Acme&#8209;Corp", "Acme&#x2011;Corp", "acme&shy;corp",
    "Acme<br>Corp", "Acme<span class=\"x\">Corp</span>",
])
def test_html_entities_and_tags_between_words_are_caught(site, rules, fragment):
    _write(site, "p/index.html", f"<p>{fragment}</p>")
    assert scan_dist(site, rules) == [("/p/index.html", "acme corp")]


def test_key_in_script_is_caught(site, rules):
    _write(site, "_astro/app.js", f'const k="{KEY}"')
    assert scan_dist(site, rules) == [("/_astro/app.js", KEY)]


def test_term_in_image_bytes_is_caught(site, rules):
    _write(site, "x.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\x1btEXtAuthor\x00Acme Corp\xff\xfe\x00")
    _write(site, "y.jpg", b"\xff\xd8\xff\xe1\x00\x10Exif\x00\x00" + KEY.encode() + b"\xff\xd9")
    assert scan_dist(site, rules) == [("/x.png", "acme corp"), ("/y.jpg", KEY)]


def test_latin1_separator_in_binary_metadata_is_caught(site, rules):
    # IPTC/EXIF text is often latin-1: 0xA0 is a no-break space, 0xAD a soft hyphen.
    _write(site, "z.jpg", b"\xff\xd8\xff\xed\x00\x10Acme\xa0Corp\x00acme\xadcorp\xff\xd9")
    assert scan_dist(site, rules) == [("/z.jpg", "acme corp")]


def test_each_file_and_rule_reported_once(site, rules):
    _write(site, "index.html", "<p>Acme Corp, acme corp, Acme&nbsp;Corp, zorbo</p>")
    assert scan_dist(site, rules) == [("/index.html", "acme corp"), ("/index.html", ZORBO)]


def test_regex_rules_are_case_insensitive(site, rules):
    _write(site, "a.txt", "ZORBO")
    assert scan_dist(site, rules) == [("/a.txt", ZORBO)]


def test_phrase_starting_with_a_symbol_is_caught(tmp_path):
    symbol_rules = load_rules(_write(tmp_path, "t/terms.txt", "@acmehq\n"))
    _write(tmp_path, "d/a.txt", "follow @acmehq today")
    assert scan_dist(tmp_path / "d", symbol_rules) == [("/a.txt", "@acmehq")]


def test_term_right_after_cjk_text_is_caught_through_utf8(site, rules):
    # Only the UTF-8 pass can see the zero-width space; the CJK letters right before
    # the term must not count as word characters.
    _write(site, "a.txt", "\u5173\u4e8eacme\u200bcorp")
    assert scan_dist(site, rules) == [("/a.txt", "acme corp")]


@pytest.mark.parametrize("fragment", [
    "<ul><li>Home</li><li>Acme&nbsp;Corp</li></ul>",
    '<a href="/">Home</a><a>Acme&#8209;Corp</a>',
    '<img src="/a.png" alt="Acme&nbsp;Corp">',
    '<meta name="description" content="Acme&#45;Corp">',
    "<p>Ac<b>me</b> Corp</p>",
    "<ul><li>Home</li><li>Acme<br>Corp</li></ul>",
    '<a href="mailto:hi@example.invalid?subject=Acme%20Corp">Mail</a>',
])
def test_markup_variants_are_caught(site, rules, fragment):
    _write(site, "p/index.html", f"<!doctype html><body>{fragment}</body>")
    assert scan_dist(site, rules) == [("/p/index.html", "acme corp")]


@pytest.mark.parametrize("name", ["logo.svg", "feed.xml", "page.astro", "post.md"])
def test_other_markup_suffixes_are_unescaped_and_stripped(site, rules, name):
    _write(site, name, "<text>Home</text><text>Acme&#160;Corp</text>")
    assert scan_dist(site, rules) == [("/" + name, "acme corp")]


@pytest.mark.parametrize("text", [
    "mailto:hi@example.invalid?subject=Acme%20Corp", "/search?q=Acme+Corp", "/x/acme%E2%80%8Bcorp",
])
def test_url_encoded_terms_are_caught(site, rules, text):
    _write(site, "_astro/u.js", f"const u = '{text}';")
    assert scan_dist(site, rules) == [("/_astro/u.js", "acme corp")]


# --- repo scan ----------------------------------------------------------------

def test_repo_scan_reads_every_tracked_file_including_non_ascii_names(tmp_path, rules):
    repo = _repo(tmp_path)
    _write(repo, "src/\u5173\u4e8e.md", "Made by Acme Corp")
    _write(repo, "checks/rules.py", "zorbo = 1")
    _write(repo, "src/ok.astro", "<p>Hello</p>")
    _write(repo, "untracked.txt", "acme corp")
    _git(repo, "add", "src", "checks")
    assert scan_repo(repo, rules) == [("checks/rules.py", ZORBO), ("src/\u5173\u4e8e.md", "acme corp")]


def test_tracked_but_missing_file_warns_and_does_not_fail(tmp_path, rules, capsys):
    repo = _repo(tmp_path)
    _write(repo, "a.txt", "hello")
    gone = _write(repo, "gone.txt", "hello")
    _git(repo, "add", ".")
    gone.unlink()
    assert scan_repo(repo, rules) == []
    assert "WARN gone.txt: tracked but missing" in capsys.readouterr().err


def test_history_finds_a_term_committed_and_later_removed(tmp_path, rules):
    repo = _repo(tmp_path)
    _write(repo, "a.txt", "hello acme corp")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "first")
    _write(repo, "a.txt", "hello")
    _git(repo, "commit", "-q", "-am", "second")
    assert scan_repo(repo, rules) == []
    assert scan_history(repo, rules) == ["acme corp"]


def test_history_covers_side_branches(tmp_path, rules):
    repo = _repo(tmp_path)
    _write(repo, "a.txt", "hello")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "first")
    _git(repo, "checkout", "-q", "-b", "side")
    _write(repo, "b.txt", "zorbo")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "side")
    _git(repo, "checkout", "-q", "-")
    assert scan_repo(repo, rules) == []
    assert scan_history(repo, rules) == [ZORBO]


def test_history_looks_inside_binary_blobs(tmp_path, rules):
    repo = _repo(tmp_path)
    _write(repo, "img.png", b"\x89PNG\r\n\x1a\n\x00\x00" + KEY.encode() + b"\x00\xff")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "image")
    _git(repo, "rm", "-q", "img.png")
    _git(repo, "commit", "-q", "-m", "drop image")
    assert scan_repo(repo, rules) == []
    assert scan_history(repo, rules) == [KEY]


# --- command line -------------------------------------------------------------

def test_main_ok_on_clean_site(site, use_terms, capsys):
    assert main([str(site)]) == 0
    assert "OK unlinked" in capsys.readouterr().out


def test_main_fails_and_names_file_and_rule(site, use_terms, capsys):
    _write(site, "a.html", "<p>Acme Corp</p>")
    assert main([str(site)]) == 1
    assert "FAIL /a.html: acme corp" in capsys.readouterr().out


def test_main_fails_when_terms_file_is_missing(site, monkeypatch, tmp_path_factory, capsys):
    missing = tmp_path_factory.mktemp("t") / "missing.txt"
    monkeypatch.setenv("FH_UNLINKED_TERMS", str(missing))
    assert main([str(site)]) == 1
    assert f"FAIL terms file not found: {missing}" in capsys.readouterr().out


def test_main_fails_when_terms_file_is_empty(site, monkeypatch, tmp_path_factory, capsys):
    empty = tmp_path_factory.mktemp("t") / "empty.txt"
    empty.write_text("# no terms\n", encoding="utf-8")
    monkeypatch.setenv("FH_UNLINKED_TERMS", str(empty))
    assert main([str(site)]) == 1
    assert f"FAIL terms file not found: {empty}" in capsys.readouterr().out


def test_main_fails_on_bad_rule(site, monkeypatch, tmp_path_factory, capsys):
    bad = tmp_path_factory.mktemp("t") / "bad.txt"
    bad.write_text("re:(unclosed\n", encoding="utf-8")
    monkeypatch.setenv("FH_UNLINKED_TERMS", str(bad))
    assert main([str(site)]) == 1
    assert "FAIL" in capsys.readouterr().out


def test_main_fails_on_missing_dist(tmp_path, use_terms, capsys):
    assert main([str(tmp_path / "nope")]) == 1
    assert "FAIL no such directory" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [[], ["d", "--repo"], ["d", "--repo", "--history"], ["d", "--history"],
                                  ["d", "--bogus"]])
def test_main_usage_errors(argv, use_terms, capsys):
    assert main(argv) == 2
    assert "usage" in capsys.readouterr().err


def test_main_repo_and_history(tmp_path, use_terms, capsys):
    repo = _repo(tmp_path)
    _write(repo, "a.txt", f"k={KEY}")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "first")
    _write(repo, "a.txt", "k=0")
    _write(repo, "b.md", "zorbo")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "second")
    dist = tmp_path / "dist"
    dist.mkdir()
    assert main([str(dist), "--repo", str(repo)]) == 1
    out = capsys.readouterr().out
    assert f"FAIL b.md: {ZORBO}" in out and "history" not in out
    assert main([str(dist), "--repo", str(repo), "--history"]) == 1
    out = capsys.readouterr().out
    assert f"FAIL history: {KEY}" in out and f"FAIL history: {ZORBO}" in out


@pytest.mark.parametrize("extra", [[], ["--history"]])
def test_main_fails_cleanly_when_repo_is_not_a_git_repository(tmp_path, use_terms, monkeypatch, capsys,
                                                               extra):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    plain = tmp_path / "plain"
    plain.mkdir()
    dist = tmp_path / "dist"
    dist.mkdir()
    assert main([str(dist), "--repo", str(plain), *extra]) == 1
    out = capsys.readouterr().out
    assert f"FAIL {plain}: not a git repository" in out and "Traceback" not in out

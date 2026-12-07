import pytest

from contrast import ratio, read_tokens, token_pairs_failing


def test_ratio_known_values():
    assert ratio("#FFFFFF", "#000000") == pytest.approx(21.0, abs=0.01)
    assert ratio("#0B7F80", "#FFFFFF") == pytest.approx(4.81, abs=0.01)
    assert ratio("#777777", "#FFFFFF") == pytest.approx(4.48, abs=0.01)


def test_read_tokens(tmp_path):
    css = tmp_path / "t.css"
    css.write_text(":root {\n  --ink: #10302F;\n  --bg: #f7fafa; /* page */\n}\n")
    assert read_tokens(css) == {"ink": "#10302F", "bg": "#F7FAFA"}


def test_failing_pair_is_reported(tmp_path):
    css = tmp_path / "t.css"
    css.write_text(":root { --ink: #777777; --bg: #FFFFFF; }")
    assert token_pairs_failing(css, [("ink", "bg", 4.5)]) == ["ink on bg: 4.48 < 4.5"]


def test_real_tokens_pass():
    from pathlib import Path
    tokens = Path(__file__).resolve().parents[2] / "src" / "styles" / "tokens.css"
    from check_a11y import TEXT_PAIRS
    assert token_pairs_failing(tokens, TEXT_PAIRS) == []


def test_unknown_token_is_reported(tmp_path):
    css = tmp_path / "t.css"
    css.write_text(":root { --ink: #777777; }")
    assert token_pairs_failing(css, [("ink", "nope", 4.5), ("gone", "ink", 4.5)]) == [
        "ink on nope: unknown token", "gone on ink: unknown token"]

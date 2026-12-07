import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"
_HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
_STYLE = re.compile(r"(?is)<style\b[^>]*>(.*?)</style>")


def _css_blocks(path):
    text = path.read_text(encoding="utf-8")
    return [text] if path.suffix == ".css" else _STYLE.findall(text)


def test_no_stray_hex_colours():
    hits = []
    for p in sorted(SRC.rglob("*")):
        if p.suffix not in (".astro", ".css") or p.name == "tokens.css":
            continue
        for block in _css_blocks(p):
            hits += [f"{p.relative_to(SRC)}: {m}" for m in _HEX.findall(block)]
    assert hits == [], "colours must live in tokens.css: " + ", ".join(hits)

"""WCAG 2.x contrast ratio between design tokens."""
import re
from pathlib import Path

_TOKEN = re.compile(r"--([\w-]+)\s*:\s*(#[0-9a-fA-F]{6})\b")


def _lum(hex_color):
    h = hex_color.lstrip("#")
    chans = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in chans]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def read_tokens(css_path):
    return {name: value.upper() for name, value in _TOKEN.findall(Path(css_path).read_text(encoding="utf-8"))}


def token_pairs_failing(css_path, pairs):
    tokens = read_tokens(css_path)
    out = []
    for fg, bg, minimum in pairs:
        fg_hex = tokens.get(fg, fg if fg.startswith("#") else None)
        bg_hex = tokens.get(bg, bg if bg.startswith("#") else None)
        if fg_hex is None or bg_hex is None:
            out.append(f"{fg} on {bg}: unknown token")
            continue
        r = ratio(fg_hex, bg_hex)
        if r < minimum:
            out.append(f"{fg} on {bg}: {r:.2f} < {minimum}")
    return out

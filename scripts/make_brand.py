#!/usr/bin/env python3
"""Generate transparent brand assets from the original white-background logo.

Usage: python3 scripts/make_brand.py [path/to/logo_with_banner_white_background.png]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SRC = Path.home() / "Documents/future health经营数据/官网素材/logo_with_banner_white_background.png"
NAVY = (21, 48, 67)
GREEN = (32, 166, 131)
WHITE = (255, 255, 255)
MARK_Y_MAX = 700      # mark occupies y 123-675; wordmark starts at y 714
WORD_X_MAX = 1108     # "h" ends x=1098; the (R) sign starts x=1123
PAD = 4


def to_rgba(rgb):
    a = rgb.astype(float)
    m = a.min(axis=2)
    alpha = np.clip((255 - m) / 223, 0, 1)
    # The source has a light sharpening halo just outside the edges; a gentle
    # curve keeps real edge coverage but suppresses that faint outer ring.
    alpha = alpha ** 1.8
    # Green/navy told apart by hue relative to coverage, so faint anti-aliased
    # edge pixels of green (blended with white) are not mistaken for navy.
    is_green = (a[..., 1] - a[..., 0]) / np.maximum(255 - m, 1) > 0.35
    out = np.zeros(a.shape[:2] + (4,), dtype=np.uint8)
    out[..., :3] = np.where(is_green[..., None], GREEN, NAVY)
    out[..., 3] = np.round(alpha * 255).astype(np.uint8)
    out[alpha < 0.04] = 0
    return out


def crop(px):
    ys, xs = np.where(px[..., 3] > 0)
    px = px[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return np.pad(px, ((PAD, PAD), (PAD, PAD), (0, 0)))


def reverse(px):
    out = px.copy()
    navy = (np.abs(px[..., :3].astype(int) - NAVY).sum(axis=2) < 10) & (px[..., 3] > 0)
    out[navy, :3] = WHITE
    return out


def icon(mark, size, bg=None):
    inner = int(size * 0.84)
    im = Image.fromarray(mark)
    s = inner / max(im.size)
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255) if bg else (0, 0, 0, 0))
    canvas.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
    return canvas


def main():
    src = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else DEFAULT_SRC
    if not src.is_file():
        print(f"source logo not found: {src}", file=sys.stderr)
        return 2
    rgb = np.asarray(Image.open(src).convert("RGB"))
    mark = crop(to_rgba(rgb[:MARK_Y_MAX]))
    word = crop(to_rgba(rgb[MARK_Y_MAX:, :WORD_X_MAX]))
    out = ROOT / "src/assets/brand"
    out.mkdir(parents=True, exist_ok=True)
    files = {
        out / "mark.png": mark,
        out / "mark-reversed.png": reverse(mark),
        out / "wordmark.png": word,
        out / "wordmark-reversed.png": reverse(word),
    }
    for p, px in files.items():
        Image.fromarray(px, "RGBA").save(p, optimize=True)
    pub = ROOT / "public"
    icon(mark, 32).save(pub / "favicon-32.png", optimize=True)
    icon(mark, 180, bg=True).convert("RGB").save(pub / "apple-touch-icon.png", optimize=True)
    (pub / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 104">\n'
        '  <path d="M51 19 C47 9 26 5 15 15 C3 26 5 45 17 59 L41 86" fill="none" stroke="#152F43" stroke-width="13" stroke-linecap="round"/>\n'
        '  <path d="M69 19 C73 9 94 5 105 15 C117 26 115 45 103 59 L79 86" fill="none" stroke="#20A683" stroke-width="13" stroke-linecap="round"/>\n'
        '  <rect x="53.5" y="24" width="13" height="77" rx="6.5" fill="#20A683"/>\n'
        '  <rect x="27" y="41" width="66" height="13" rx="6.5" fill="#20A683"/>\n'
        '</svg>\n')
    for p in [*files, pub / "favicon-32.png", pub / "apple-touch-icon.png"]:
        print(p.relative_to(ROOT), Image.open(p).size)
    return 0


if __name__ == "__main__":
    sys.exit(main())

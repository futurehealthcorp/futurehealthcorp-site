from pathlib import Path
from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BRAND = ROOT / "src" / "assets" / "brand"
NAVY = np.array([21, 48, 67])
GREEN = np.array([32, 166, 131])


def _rgba(name):
    im = Image.open(BRAND / name)
    assert im.mode == "RGBA", f"{name} must have an alpha channel"
    return np.asarray(im).astype(int)


def _share(px, colour):
    opaque = px[px[..., 3] > 200][:, :3]
    return (np.abs(opaque - colour).sum(axis=1) < 30).mean()


def test_all_brand_files_exist():
    for n in ["mark.png", "mark-reversed.png", "wordmark.png", "wordmark-reversed.png"]:
        assert (BRAND / n).is_file(), n
    assert (ROOT / "public" / "favicon-32.png").is_file()
    assert (ROOT / "public" / "apple-touch-icon.png").is_file()


def test_backgrounds_are_transparent():
    for n in ["mark.png", "mark-reversed.png", "wordmark.png", "wordmark-reversed.png"]:
        px = _rgba(n)
        corners = [px[0, 0, 3], px[0, -1, 3], px[-1, 0, 3], px[-1, -1, 3]]
        assert max(corners) == 0, f"{n} corners are not transparent"
        assert (px[..., 3] == 0).mean() > 0.3, f"{n} is mostly opaque: white background left in?"


def test_mark_has_both_brand_colours():
    px = _rgba("mark.png")
    assert _share(px, NAVY) > 0.2 and _share(px, GREEN) > 0.4


def test_reversed_mark_turns_navy_white_and_keeps_green():
    px = _rgba("mark-reversed.png")
    assert _share(px, NAVY) < 0.01
    assert _share(px, np.array([255, 255, 255])) > 0.2 and _share(px, GREEN) > 0.4


def test_wordmark_has_no_registered_sign():
    # The (R) floats at the top right of the "h"; the "h" stem reaches the baseline.
    # The right-most opaque columns must reach the lower part of the image.
    px = _rgba("wordmark.png")
    alpha = px[..., 3] > 128
    cols = np.where(alpha.any(axis=0))[0]
    last = alpha[:, cols[-12]:]
    rows = np.where(last.any(axis=1))[0]
    assert rows.max() > alpha.shape[0] * 0.8, "right edge looks like a floating (R) sign"
    assert 6.5 < alpha.shape[1] / alpha.shape[0] < 10, "unexpected wordmark aspect ratio"


def test_wordmark_is_navy_and_reversed_is_white():
    assert _share(_rgba("wordmark.png"), NAVY) > 0.9
    assert _share(_rgba("wordmark-reversed.png"), np.array([255, 255, 255])) > 0.9
